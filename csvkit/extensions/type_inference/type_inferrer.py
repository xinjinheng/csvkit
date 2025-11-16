#!/usr/bin/env python
"""
Core type inference module with machine learning capabilities.
"""

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split
from collections import defaultdict, Counter
import re
import json

from .type_definitions import TypeDefinitions

class TypeInferrer:
    """
    Type inference engine that uses both rule-based validation and machine learning.
    """
    
    def __init__(self, custom_types_file=None):
        self.type_defs = TypeDefinitions()
        self.model = None
        self.vectorizer = None
        self.type_labels = None
        
        # Load custom types if provided
        if custom_types_file:
            self.load_custom_types(custom_types_file)
        
        # Initialize ML model
        self._initialize_ml_model()
    
    def load_custom_types(self, file_path):
        """Load custom type definitions from JSON file."""
        with open(file_path, 'r') as f:
            custom_types = json.load(f)
        
        for type_name, config in custom_types.items():
            # Create validator function from regex or custom logic
            if 'regex' in config:
                pattern = re.compile(config['regex'])
                validator = lambda x, p=pattern: p.match(str(x)) is not None
            elif 'function' in config:
                # Execute the function string to create validator
                validator = eval(config['function'])
            else:
                continue
            
            self.type_defs.add_custom_type(
                type_name,
                config.get('name', type_name),
                validator,
                config.get('priority', 100)
            )
    
    def _initialize_ml_model(self):
        """Initialize and train a simple ML model for type inference."""
        # Create training data from type definitions
        training_data = []
        labels = []
        
        # Generate synthetic training data for each type
        for type_name, type_info in self.type_defs.get_types().items():
            # Skip text type for now
            if type_name == 'text':
                continue
            
            # Generate synthetic examples
            examples = self._generate_synthetic_examples(type_name)
            for example in examples:
                training_data.append(example)
                labels.append(type_name)
        
        if not training_data:
            return
        
        # Split data for training
        X_train, X_test, y_train, y_test = train_test_split(
            training_data, labels, test_size=0.2, random_state=42
        )
        
        # Vectorize the data
        self.vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(1, 3))
        X_train_vec = self.vectorizer.fit_transform(X_train)
        
        # Train Naive Bayes classifier
        self.model = MultinomialNB()
        self.model.fit(X_train_vec, y_train)
        
        # Store type labels
        self.type_labels = list(set(labels))
    
    def _generate_synthetic_examples(self, type_name):
        """Generate synthetic examples for a given type, including edge cases."""
        examples = []
        
        if type_name == 'integer':
            examples = [str(x) for x in range(100, 200)] + ["0", "-100", "1000000", "999999999"]
        elif type_name == 'float':
            examples = [f"{x}.{y}" for x in range(100, 150) for y in range(10, 20)] + ["0.0", "-123.45", "12345.6789", ".5"]
        elif type_name == 'date':
            examples = [
                "2023-01-01", "2023/02/15", "03/30/2023", "2023-12-31",
                "Jan 1, 2023", "February 15, 2023", "30 Mar 2023", "31 Dec 2023",
                "0001-01-01", "9999-12-31", "2020-02-29", "2021-02-28",  # 边缘日期
                "1/1/23", "12/31/99", "2023.05.15"  # 非标准格式
            ]
        elif type_name == 'datetime':
            examples = [
                "2023-01-01 12:00:00", "2023-02-15T14:30:00",
                "03/30/2023 09:15:45", "2023-12-31 23:59:59",
                "2023-01-01T00:00:00Z", "2023-06-15 10:30:45.123456",  # 带时区和毫秒
                "1/1/23 12:00", "2023.05.15 14:30"  # 非标准格式
            ]
        elif type_name == 'zipcode':
            examples = ["12345", "67890-1234", "90210", "10001", "00501", "00000", "99999-9999", "1234"]  # 包含前导零、边界值和不完整邮编
        elif type_name == 'ipv4':
            examples = [
                "192.168.1.1", "10.0.0.1", "8.8.8.8", "172.16.0.1",
                "0.0.0.0", "255.255.255.255", "127.0.0.1", "100.100.100.100"
            ]
        elif type_name == 'ipv6':
            examples = [
                "2001:0db8:85a3:0000:0000:8a2e:0370:7334",
                "::1", "fe80::1ff:fe23:4567:890a", "2001:db8::", "::ffff:192.0.2.1"
            ]
        elif type_name == 'email':
            examples = [
                "user@example.com", "test.name123@gmail.com",
                "info@company.org", "contact@domain.net",
                "a@b.co", "user.name+tag@domain.com", "user-name@domain.co.uk"  # 边缘邮箱格式
            ]
        elif type_name == 'url':
            examples = [
                "https://example.com", "http://www.test.org",
                "ftp://ftp.server.com", "https://sub.domain.io/page",
                "http://localhost:8000", "https://example.com/path?query=1#fragment"  # 本地地址和带参数的URL
            ]
        elif type_name == 'ssn':
            examples = ["123-45-6789", "987-65-4321", "555-12-3456", "000-00-0000"]  # 包含全零SSN
        
        return examples
    
    def infer_column_type(self, column_data, column_name=""):
        """
        Infer the most appropriate type for a column.
        
        Args:
            column_data: List or Series of data values
            column_name: Name of the column for semantic analysis
            
        Returns:
            Tuple of (best_type_name, confidence_score)
        """
        # Convert to list if it's a Series
        if isinstance(column_data, pd.Series):
            column_data = column_data.tolist()
        
        # Remove None/NaN values
        data = [x for x in column_data if x is not None and x != '']
        if not data:
            return 'text', 0.0
        
        # Step 1: Rule-based validation for each type
        type_counts = defaultdict(int)
        total_valid = 0
        
        for value in data:
            valid_types = []
            for type_name, type_info in self.type_defs.get_types().items():
                if type_info['validator'](value):
                    valid_types.append(type_name)
            
            if valid_types:
                total_valid += 1
                for type_name in valid_types:
                    type_counts[type_name] += 1
        
        # Calculate validation scores
        validation_scores = {}
        for type_name, count in type_counts.items():
            validation_scores[type_name] = count / len(data)
        
        # Step 2: ML-based type prediction (if model exists)
        ml_scores = {}
        if self.model and self.vectorizer:
            # Vectorize the data
            data_str = [str(x) for x in data]
            data_vec = self.vectorizer.transform(data_str)
            
            # Predict probabilities
            probabilities = self.model.predict_proba(data_vec)
            avg_probs = np.mean(probabilities, axis=0)
            
            ml_scores = dict(zip(self.model.classes_, avg_probs))
        
        # Step 3: Column name semantic analysis
        name_score = self._analyze_column_name(column_name)
        
        # Step 4: Data distribution analysis
        dist_score = self._analyze_data_distribution(data)
        
        # Step 5: Combine all scores with weights
        all_types = set(validation_scores.keys()) | set(ml_scores.keys()) | set(name_score.keys()) | set(dist_score.keys())
        
        final_scores = defaultdict(float)
        for type_name in all_types:
            # Weight factors
            validation_weight = 0.5
            ml_weight = 0.2 if self.model else 0.0
            name_weight = 0.2
            dist_weight = 0.1
            
            # Calculate weighted score
            score = 0.0
            score += validation_scores.get(type_name, 0.0) * validation_weight
            score += ml_scores.get(type_name, 0.0) * ml_weight
            score += name_score.get(type_name, 0.0) * name_weight
            score += dist_score.get(type_name, 0.0) * dist_weight
            
            final_scores[type_name] = score
        
        # Step 6: Resolve conflicts using priority
        if final_scores:
            # Sort by score descending, then priority ascending
            sorted_types = sorted(
                final_scores.items(),
                key=lambda x: (-x[1], self.type_defs.get_types().get(x[0], {}).get('priority', 1000))
            )
            return sorted_types[0][0], sorted_types[0][1]
        
        # Fallback to text if no type matches
        return 'text', 0.0
    
    def _analyze_column_name(self, column_name):
        """Analyze column name to infer type."""
        scores = defaultdict(float)
        if not column_name:
            return scores
        
        name_lower = column_name.lower()
        
        # Keyword mappings to types
        keyword_map = {
            'zip': 'zipcode',
            'zipcode': 'zipcode',
            'postal': 'zipcode',
            'ip': 'ipv4',
            'ipv4': 'ipv4',
            'ipv6': 'ipv6',
            'email': 'email',
            'mail': 'email',
            'phone': 'phone_number',
            'tel': 'phone_number',
            'telephone': 'phone_number',
            'url': 'url',
            'website': 'url',
            'web': 'url',
            'ssn': 'ssn',
            'social': 'ssn',
            'date': 'date',
            'datetime': 'datetime',
            'time': 'time',
            'integer': 'integer',
            'int': 'integer',
            'float': 'float',
            'number': 'number',
            'amount': 'float',
            'price': 'float',
            'cost': 'float',
            'isbn': 'isbn13',
            'credit': 'credit_card',
            'card': 'credit_card'
        }
        
        for keyword, type_name in keyword_map.items():
            if keyword in name_lower:
                scores[type_name] += 0.5
        
        return scores
    
    def _analyze_data_distribution(self, data):
        """Analyze data distribution to infer type."""
        scores = defaultdict(float)
        data_str = [str(x) for x in data]
        
        # Check length distribution
        lengths = [len(x) for x in data_str]
        unique_lengths = len(set(lengths))
        avg_length = sum(lengths) / len(lengths)
        
        # ZIP codes (5 or 10 characters)
        if unique_lengths <= 2 and (avg_length in [5.0, 10.0]):
            scores['zipcode'] += 0.3
        
        # SSN (11 characters)
        if unique_lengths == 1 and avg_length == 11:
            scores['ssn'] += 0.3
        
        # IP addresses (various lengths but contain dots/colons)
        has_dots = sum(1 for x in data_str if '.' in x) / len(data_str)
        has_colons = sum(1 for x in data_str if ':' in x) / len(data_str)
        
        if has_dots > 0.9:
            scores['ipv4'] += 0.3
        elif has_colons > 0.9:
            scores['ipv6'] += 0.3
        
        # Dates (contain slashes or dashes)
        has_slashes = sum(1 for x in data_str if '/' in x) / len(data_str)
        has_dashes = sum(1 for x in data_str if '-' in x) / len(data_str)
        
        if has_slashes > 0.5 or has_dashes > 0.5:
            scores['date'] += 0.2
        
        # Numbers (all digits or contain single dot)
        is_digit = sum(1 for x in data_str if x.isdigit()) / len(data_str)
        has_single_dot = sum(1 for x in data_str if x.count('.') == 1) / len(data_str)
        
        if is_digit > 0.9:
            scores['integer'] += 0.3
        elif has_single_dot > 0.7:
            scores['float'] += 0.3
        
        return scores
    
    def fine_tune(self, X, y):
        """
        Fine-tune the ML model with user-provided labeled data.
        
        Args:
            X: List of input values
            y: List of corresponding type labels
        
        Returns:
            None
        """
        if not X or not y:
            return
        
        # Ensure X and y have the same length
        if len(X) != len(y):
            raise ValueError("Input data and labels must have the same length")
        
        # Convert X to string representation
        X_str = [str(x) for x in X]
        
        # Initialize vectorizer if not already initialized
        if not self.vectorizer:
            self.vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(1, 3))
            X_vec = self.vectorizer.fit_transform(X_str)
        else:
            X_vec = self.vectorizer.transform(X_str)
        
        # Initialize model if not already initialized
        if not self.model:
            self.model = MultinomialNB()
            self.model.fit(X_vec, y)
        else:
            # Use partial fit for incremental learning
            self.model.partial_fit(X_vec, y)
        
        # Update type labels
        self.type_labels = list(set(self.type_labels + y) if self.type_labels else y)
    
    def infer_types(self, df, column_names=None):
        """Infer types for all columns in a DataFrame.
        
        Args:
            df: Pandas DataFrame
            column_names: Optional list of column names to use for inference
            
        Returns:
            Dict mapping column names to (type_name, confidence_score)
        """
        results = {}
        
        for col_idx, column in enumerate(df.columns):
            col_name = column if column_names is None else column_names[col_idx]
            col_data = df[column].tolist()
            type_name, confidence = self.infer_column_type(col_data, col_name)
            results[col_name] = (type_name, confidence)
        
        return results
