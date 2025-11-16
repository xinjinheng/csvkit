#!/usr/bin/env python
"""
CSV data quality scoring module.
"""

import pandas as pd
import numpy as np
from collections import Counter
import re

class QualityScorer:
    """
    Data quality scoring engine that evaluates CSV data from multiple dimensions.
    """
    
    def __init__(self):
        self.dimensions = ['completeness', 'consistency', 'accuracy', 'uniqueness', 'timeliness']
    
    def score(self, df, column_configs=None):
        """
        Calculate overall quality score and dimension-wise scores.
        
        Args:
            df: Pandas DataFrame
            column_configs: Dict of column-specific configurations
            
        Returns:
            Dict containing overall score and dimension scores
        """
        scores = {}
        
        # Calculate dimension-wise scores
        completeness_score = self._score_completeness(df)
        consistency_score = self._score_consistency(df, column_configs)
        accuracy_score = self._score_accuracy(df, column_configs)
        uniqueness_score = self._score_uniqueness(df)
        timeliness_score = self._score_timeliness(df, column_configs)
        
        scores['completeness'] = completeness_score
        scores['consistency'] = consistency_score
        scores['accuracy'] = accuracy_score
        scores['uniqueness'] = uniqueness_score
        scores['timeliness'] = timeliness_score
        
        # Calculate overall score (weighted average)
        weights = {
            'completeness': 0.25,
            'consistency': 0.2,
            'accuracy': 0.25,
            'uniqueness': 0.15,
            'timeliness': 0.15
        }
        
        overall_score = sum(score * weights[dim] for dim, score in scores.items())
        scores['overall'] = round(overall_score, 2)
        
        return scores
    
    def _score_completeness(self, df):
        """
        Score completeness based on missing values.
        
        Returns: 0-100 score
        """
        total_cells = df.size
        if total_cells == 0:
            return 0.0
        
        missing_cells = df.isnull().sum().sum()
        completeness = 1.0 - (missing_cells / total_cells)
        
        return round(completeness * 100, 2)
    
    def _score_consistency(self, df, column_configs=None):
        """
        Score consistency based on format uniformity.
        
        Returns: 0-100 score
        """
        if column_configs is None:
            column_configs = {}
        
        consistency_scores = []
        
        for column in df.columns:
            config = column_configs.get(column, {})
            dtype = str(df[column].dtype)
            
            # Check format consistency
            if 'format' in config:
                pattern = re.compile(config['format'])
                valid_count = 0
                total_count = 0
                
                for value in df[column].dropna():
                    total_count += 1
                    if pattern.match(str(value)):
                        valid_count += 1
                
                if total_count > 0:
                    col_consistency = valid_count / total_count
                    consistency_scores.append(col_consistency)
            
            # Check data type consistency
            elif 'type' in config:
                expected_type = config['type']
                valid_count = 0
                total_count = 0
                
                for value in df[column].dropna():
                    total_count += 1
                    if self._check_data_type(value, expected_type):
                        valid_count += 1
                
                if total_count > 0:
                    col_consistency = valid_count / total_count
                    consistency_scores.append(col_consistency)
            
            # Check general consistency (value distribution)
            else:
                if dtype == 'object':
                    # For text columns, check uniqueness ratio
                    unique_ratio = df[column].nunique() / len(df[column].dropna()) if len(df[column].dropna()) > 0 else 0
                    # Lower unique ratio indicates more consistency (for categorical data)
                    consistency_scores.append(1 - unique_ratio)
                else:
                    # For numeric columns, check coefficient of variation
                    mean = df[column].mean()
                    std = df[column].std()
                    if mean != 0:
                        cv = std / abs(mean)
                        # Lower CV indicates more consistency
                        consistency_scores.append(1 - min(cv, 1.0))
                    else:
                        consistency_scores.append(1.0)
        
        if not consistency_scores:
            return 100.0
        
        avg_consistency = sum(consistency_scores) / len(consistency_scores)
        return round(avg_consistency * 100, 2)
    
    def _check_data_type(self, value, expected_type):
        """Check if value matches expected data type."""
        try:
            if expected_type == 'integer':
                int(value)
                return True
            elif expected_type == 'float':
                float(value)
                return True
            elif expected_type == 'date':
                pd.to_datetime(value, errors='raise')
                return True
            elif expected_type == 'datetime':
                pd.to_datetime(value, errors='raise')
                return True
            elif expected_type == 'boolean':
                str(value).lower() in ['true', 'false', '1', '0']
                return True
            else:
                return isinstance(value, str)
        except:
            return False
    
    def _score_accuracy(self, df, column_configs=None):
        """
        Score accuracy based on data validity rules.
        
        Returns: 0-100 score
        """
        if column_configs is None:
            column_configs = {}
        
        accuracy_scores = []
        
        for column in df.columns:
            config = column_configs.get(column, {})
            
            if 'valid_values' in config:
                # Check against valid values list
                valid_values = config['valid_values']
                valid_count = df[column].dropna().isin(valid_values).sum()
                total_count = len(df[column].dropna())
                
                if total_count > 0:
                    col_accuracy = valid_count / total_count
                    accuracy_scores.append(col_accuracy)
            
            elif 'valid_range' in config:
                # Check numeric range
                min_val, max_val = config['valid_range']
                valid_count = df[column].dropna().between(min_val, max_val).sum()
                total_count = len(df[column].dropna())
                
                if total_count > 0:
                    col_accuracy = valid_count / total_count
                    accuracy_scores.append(col_accuracy)
            
            elif 'validator' in config:
                # Custom validation function
                validator = config['validator']
                valid_count = 0
                total_count = 0
                
                for value in df[column].dropna():
                    total_count += 1
                    if validator(value):
                        valid_count += 1
                
                if total_count > 0:
                    col_accuracy = valid_count / total_count
                    accuracy_scores.append(col_accuracy)
            
            elif 'email' in str(column).lower():
                # Email validation
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                pattern = re.compile(email_pattern)
                valid_count = df[column].dropna().apply(lambda x: bool(pattern.match(str(x)))).sum()
                total_count = len(df[column].dropna())
                
                if total_count > 0:
                    col_accuracy = valid_count / total_count
                    accuracy_scores.append(col_accuracy)
            
            elif 'url' in str(column).lower():
                # URL validation
                url_pattern = r'^(https?|ftp)://[^\s/$.?#].[^\s]*$'
                pattern = re.compile(url_pattern)
                valid_count = df[column].dropna().apply(lambda x: bool(pattern.match(str(x)))).sum()
                total_count = len(df[column].dropna())
                
                if total_count > 0:
                    col_accuracy = valid_count / total_count
                    accuracy_scores.append(col_accuracy)
        
        if not accuracy_scores:
            return 100.0
        
        avg_accuracy = sum(accuracy_scores) / len(accuracy_scores)
        return round(avg_accuracy * 100, 2)
    
    def _score_uniqueness(self, df):
        """
        Score uniqueness based on duplicate records.
        
        Returns: 0-100 score
        """
        if len(df) == 0:
            return 100.0
        
        # Check duplicate rows
        duplicate_rows = df.duplicated().sum()
        uniqueness = 1.0 - (duplicate_rows / len(df))
        
        return round(uniqueness * 100, 2)
    
    def _score_timeliness(self, df, column_configs=None):
        """
        Score timeliness based on date values.
        
        Returns: 0-100 score
        """
        if column_configs is None:
            column_configs = {}
        
        timeliness_scores = []
        
        for column in df.columns:
            if df[column].dtype == 'datetime64[ns]' or 'date' in str(column).lower():
                try:
                    # Convert to datetime if not already
                    dates = pd.to_datetime(df[column], errors='coerce')
                    dates = dates.dropna()
                    
                    if len(dates) == 0:
                        continue
                    
                    # Check if dates are within a reasonable range
                    min_date = dates.min()
                    max_date = dates.max()
                    
                    # Assume data should be within last 10 years
                    current_time = pd.Timestamp.now()
                    ten_years_ago = current_time - pd.Timedelta(days=365*10)
                    
                    # Calculate percentage of dates within the range
                    valid_dates = dates[(dates >= ten_years_ago) & (dates <= current_time)]
                    valid_ratio = len(valid_dates) / len(dates)
                    
                    timeliness_scores.append(valid_ratio)
                except:
                    continue
        
        if not timeliness_scores:
            return 100.0
        
        avg_timeliness = sum(timeliness_scores) / len(timeliness_scores)
        return round(avg_timeliness * 100, 2)
    
    def generate_report(self, df, column_configs=None):
        """
        Generate a comprehensive quality report.
        
        Returns: Dict containing scores and detailed report
        """
        scores = self.score(df, column_configs)
        
        report = {
            'scores': scores,
            'summary': {
                'total_rows': len(df),
                'total_columns': len(df.columns),
                'total_cells': df.size,
                'missing_cells': df.isnull().sum().sum(),
                'duplicate_rows': df.duplicated().sum()
            },
            'column_details': {}
        }
        
        # Add column-level details
        for column in df.columns:
            col_data = df[column]
            missing_count = col_data.isnull().sum()
            duplicate_count = len(col_data) - col_data.nunique()
            
            report['column_details'][column] = {
                'missing_values': missing_count,
                'missing_ratio': round(missing_count / len(col_data), 4) if len(col_data) > 0 else 0,
                'duplicate_values': duplicate_count,
                'unique_values': col_data.nunique(),
                'dtype': str(col_data.dtype)
            }
        
        return report
