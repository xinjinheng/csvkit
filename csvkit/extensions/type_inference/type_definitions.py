#!/usr/bin/env python
"""
Definition of supported data types and their validation rules.
"""

import re
import ipaddress
import isbnlib
import phonenumbers
import creditcard
from datetime import datetime

class TypeDefinitions:
    """
    Define supported data types and their validation rules.
    """
    
    def __init__(self):
        self.types = {
            'text': {
                'name': 'Text',
                'validator': self._validate_text,
                'priority': 1
            },
            'number': {
                'name': 'Number',
                'validator': self._validate_number,
                'priority': 2
            },
            'integer': {
                'name': 'Integer',
                'validator': self._validate_integer,
                'priority': 3
            },
            'float': {
                'name': 'Float',
                'validator': self._validate_float,
                'priority': 4
            },
            'date': {
                'name': 'Date',
                'validator': self._validate_date,
                'priority': 5
            },
            'datetime': {
                'name': 'DateTime',
                'validator': self._validate_datetime,
                'priority': 6
            },
            'time': {
                'name': 'Time',
                'validator': self._validate_time,
                'priority': 7
            },
            'zipcode': {
                'name': 'ZIP Code',
                'validator': self._validate_zipcode,
                'priority': 8
            },
            'ipv4': {
                'name': 'IPv4 Address',
                'validator': self._validate_ipv4,
                'priority': 9
            },
            'ipv6': {
                'name': 'IPv6 Address',
                'validator': self._validate_ipv6,
                'priority': 10
            },
            'isbn10': {
                'name': 'ISBN-10',
                'validator': self._validate_isbn10,
                'priority': 11
            },
            'isbn13': {
                'name': 'ISBN-13',
                'validator': self._validate_isbn13,
                'priority': 12
            },
            'credit_card': {
                'name': 'Credit Card',
                'validator': self._validate_credit_card,
                'priority': 13
            },
            'email': {
                'name': 'Email',
                'validator': self._validate_email,
                'priority': 14
            },
            'phone_number': {
                'name': 'Phone Number',
                'validator': self._validate_phone_number,
                'priority': 15
            },
            'url': {
                'name': 'URL',
                'validator': self._validate_url,
                'priority': 16
            },
            'ssn': {
                'name': 'SSN',
                'validator': self._validate_ssn,
                'priority': 17
            }
        }
    
    def _validate_text(self, value):
        """Validate if value is text."""
        return isinstance(value, str)
    
    def _validate_integer(self, value):
        """Validate if value is integer."""
        try:
            int(value)
            return True
        except (ValueError, TypeError):
            return False
    
    def _validate_float(self, value):
        """Validate if value is float."""
        try:
            float(value)
            return True
        except (ValueError, TypeError):
            return False
    
    def _validate_number(self, value):
        """Validate if value is number (integer or float)."""
        return self._validate_integer(value) or self._validate_float(value)
    
    def _validate_date(self, value):
        """Validate if value is a date."""
        date_formats = [
            '%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d',
            '%b %d, %Y', '%B %d, %Y', '%d %b %Y', '%d %B %Y'
        ]
        for fmt in date_formats:
            try:
                datetime.strptime(str(value), fmt)
                return True
            except (ValueError, TypeError):
                continue
        return False
    
    def _validate_datetime(self, value):
        """Validate if value is a datetime."""
        datetime_formats = [
            '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S',
            '%m/%d/%Y %H:%M:%S', '%d/%m/%Y %H:%M:%S'
        ]
        for fmt in datetime_formats:
            try:
                datetime.strptime(str(value), fmt)
                return True
            except (ValueError, TypeError):
                continue
        return False
    
    def _validate_time(self, value):
        """Validate if value is a time."""
        time_formats = ['%H:%M:%S', '%H:%M']
        for fmt in time_formats:
            try:
                datetime.strptime(str(value), fmt)
                return True
            except (ValueError, TypeError):
                continue
        return False
    
    def _validate_zipcode(self, value):
        """Validate if value is a ZIP code."""
        zip_pattern = r'^\d{5}(-\d{4})?$'
        return re.match(zip_pattern, str(value)) is not None
    
    def _validate_ipv4(self, value):
        """Validate if value is an IPv4 address."""
        try:
            ipaddress.IPv4Address(str(value))
            return True
        except (ipaddress.AddressValueError, TypeError):
            return False
    
    def _validate_ipv6(self, value):
        """Validate if value is an IPv6 address."""
        try:
            ipaddress.IPv6Address(str(value))
            return True
        except (ipaddress.AddressValueError, TypeError):
            return False
    
    def _validate_isbn10(self, value):
        """Validate if value is an ISBN-10."""
        try:
            return isbnlib.is_isbn10(str(value))
        except (TypeError):
            return False
    
    def _validate_isbn13(self, value):
        """Validate if value is an ISBN-13."""
        try:
            return isbnlib.is_isbn13(str(value))
        except (TypeError):
            return False
    
    def _validate_credit_card(self, value):
        """Validate if value is a credit card number."""
        try:
            return creditcard.is_valid(str(value))
        except (TypeError):
            return False
    
    def _validate_email(self, value):
        """Validate if value is an email address."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(email_pattern, str(value)) is not None
    
    def _validate_phone_number(self, value):
        """Validate if value is a phone number."""
        try:
            # Try US format first, then generic
            if phonenumbers.is_valid_number(phonenumbers.parse(str(value), 'US')):
                return True
            return phonenumbers.is_valid_number(phonenumbers.parse(str(value)))
        except (phonenumbers.phonenumberutil.NumberParseException, TypeError):
            return False
    
    def _validate_url(self, value):
        """Validate if value is a URL."""
        url_pattern = r'^(https?|ftp)://[^\s/$.?#].[^\s]*$'
        return re.match(url_pattern, str(value)) is not None
    
    def _validate_ssn(self, value):
        """Validate if value is a Social Security Number."""
        ssn_pattern = r'^\d{3}-\d{2}-\d{4}$'
        return re.match(ssn_pattern, str(value)) is not None
    
    def get_types(self):
        """Get all supported types."""
        return self.types
    
    def add_custom_type(self, type_name, name, validator, priority):
        """Add a custom type definition."""
        self.types[type_name] = {
            'name': name,
            'validator': validator,
            'priority': priority
        }
    
    def remove_type(self, type_name):
        """Remove a type definition."""
        if type_name in self.types:
            del self.types[type_name]
