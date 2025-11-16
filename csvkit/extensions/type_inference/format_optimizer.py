#!/usr/bin/env python
"""
Format optimizer that applies optimal formatting based on inferred data types.
"""

import pandas as pd
from datetime import datetime
import re

class FormatOptimizer:
    """
    Optimize CSV formatting based on inferred data types.
    """
    
    def __init__(self):
        self.format_rules = {
            'zipcode': self._format_zipcode,
            'date': self._format_date,
            'datetime': self._format_datetime,
            'time': self._format_time,
            'integer': self._format_integer,
            'float': self._format_float,
            'ipv4': self._format_ipv4,
            'ipv6': self._format_ipv6,
            'isbn10': self._format_isbn,
            'isbn13': self._format_isbn,
            'credit_card': self._format_credit_card,
            'email': self._format_email,
            'phone_number': self._format_phone_number,
            'url': self._format_url,
            'ssn': self._format_ssn
        }
    
    def optimize_column(self, column_data, data_type):
        """
        Optimize formatting for a single column based on its data type.
        
        Args:
            column_data: List or Series of data values
            data_type: Inferred data type name
            
        Returns:
            List of formatted values
        """
        # Convert to list if it's a Series
        if isinstance(column_data, pd.Series):
            column_data = column_data.tolist()
        
        # Get formatting function
        format_func = self.format_rules.get(data_type, lambda x: x)
        
        # Apply formatting
        formatted_data = []
        for value in column_data:
            if value is None or value == '':
                formatted_data.append(value)
                continue
            
            try:
                formatted_value = format_func(value)
                formatted_data.append(formatted_value)
            except Exception:
                # Fallback to original value if formatting fails
                formatted_data.append(value)
        
        return formatted_data
    
    def optimize_dataframe(self, df, column_types):
        """
        Optimize formatting for an entire DataFrame based on column types.
        
        Args:
            df: Pandas DataFrame
            column_types: Dict mapping column names to data types
            
        Returns:
            Formatted Pandas DataFrame
        """
        formatted_df = df.copy()
        
        for column_name, data_type in column_types.items():
            if column_name in formatted_df.columns:
                formatted_df[column_name] = self.optimize_column(
                    formatted_df[column_name], data_type
                )
        
        return formatted_df
    
    def _format_zipcode(self, value):
        """Format ZIP code (ensure 5 digits, add leading zeros if needed)."""
        zip_str = str(value).strip()
        
        # Handle 5-digit ZIP codes
        if '-' not in zip_str:
            return zip_str.zfill(5)
        # Handle ZIP+4
        else:
            zip_part, plus4_part = zip_str.split('-', 1)
            return f"{zip_part.zfill(5)}-{plus4_part.zfill(4)}"
    
    def _format_date(self, value):
        """Format date to ISO 8601 format (YYYY-MM-DD)."""
        date_formats = [
            '%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d',
            '%b %d, %Y', '%B %d, %Y', '%d %b %Y', '%d %B %Y'
        ]
        
        value_str = str(value).strip()
        
        for fmt in date_formats:
            try:
                dt = datetime.strptime(value_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        return value
    
    def _format_datetime(self, value):
        """Format datetime to ISO 8601 format (YYYY-MM-DDTHH:MM:SS)."""
        datetime_formats = [
            '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S',
            '%m/%d/%Y %H:%M:%S', '%d/%m/%Y %H:%M:%S',
            '%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M'
        ]
        
        value_str = str(value).strip()
        
        for fmt in datetime_formats:
            try:
                dt = datetime.strptime(value_str, fmt)
                return dt.strftime('%Y-%m-%dT%H:%M:%S')
            except ValueError:
                continue
        
        # Try date format if datetime fails
        return self._format_date(value)
    
    def _format_time(self, value):
        """Format time to HH:MM:SS format."""
        time_formats = ['%H:%M:%S', '%H:%M']
        
        value_str = str(value).strip()
        
        for fmt in time_formats:
            try:
                dt = datetime.strptime(value_str, fmt)
                return dt.strftime('%H:%M:%S')
            except ValueError:
                continue
        
        return value
    
    def _format_integer(self, value):
        """Format as integer (remove decimal points)."""
        return str(int(float(value)))
    
    def _format_float(self, value):
        """Format float consistently."""
        return str(float(value))
    
    def _format_ipv4(self, value):
        """Format IPv4 address (ensure valid format)."""
        return str(value).strip()
    
    def _format_ipv6(self, value):
        """Format IPv6 address (ensure valid format)."""
        return str(value).strip()
    
    def _format_isbn(self, value):
        """Format ISBN (normalize)."""
        return str(value).strip().replace('-', '')
    
    def _format_credit_card(self, value):
        """Format credit card (ensure consistent formatting)."""
        return str(value).strip().replace(' ', '').replace('-', '')
    
    def _format_email(self, value):
        """Format email (lowercase domain part)."""
        value_str = str(value).strip()
        if '@' in value_str:
            local_part, domain_part = value_str.split('@', 1)
            return f"{local_part}@{domain_part.lower()}"
        return value_str
    
    def _format_phone_number(self, value):
        """Format phone number (normalize US format)."""
        import phonenumbers
        
        try:
            parsed = phonenumbers.parse(str(value), 'US')
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        except:
            return str(value).strip()
    
    def _format_url(self, value):
        """Format URL (ensure lowercase scheme)."""
        value_str = str(value).strip()
        if value_str.startswith('HTTP://'):
            return f"http://{value_str[7:]}"
        elif value_str.startswith('HTTPS://'):
            return f"https://{value_str[8:]}"
        return value_str
    
    def _format_ssn(self, value):
        """Format SSN (ensure XXX-XX-XXXX format)."""
        value_str = str(value).strip().replace('-', '')
        if len(value_str) == 9:
            return f"{value_str[:3]}-{value_str[3:5]}-{value_str[5:]}"
        return value
