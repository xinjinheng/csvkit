#!/usr/bin/env python


class CustomException(Exception):
    """ 
    A base exception that handles pretty-printing errors for command-line tools.
    """

    def __init__(self, msg, details=None):
        self.msg = msg
        self.details = details
        super().__init__(msg)

    def __unicode__(self):
        return self.msg

    def __str__(self):
        if self.details:
            return f"{self.msg}"\nDetails: {self.details}
        return self.msg


class ColumnIdentifierError(CustomException):
    """ 
    Exception raised when the user supplies an invalid column identifier.
    """
    pass


class InvalidValueForTypeException(CustomException):
    """ 
    Exception raised when a value can not be normalized to a specified type.
    """

    def __init__(self, index, value, normal_type):
        self.index = index
        self.value = value
        self.normal_type = normal_type
        msg = 'Unable to convert "%s" to type %s (at index %i)' % (value, normal_type, index)
        super().__init__(msg)


class RequiredHeaderError(CustomException):
    """ 
    Exception raised when an operation requires a CSV file to have a header row.
    """
    pass


class FileError(CustomException):
    """ 
    Base exception for file-related errors.
    """
    pass


class FileNotFoundError(FileError):
    """ 
    Exception raised when a file is not found.
    """
    def __init__(self, file_path, suggestions=None):
        self.file_path = file_path
        self.suggestions = suggestions
        msg = f"File not found: {file_path}"
        if suggestions:
            msg += f"\nDid you mean one of these? {', '.join(suggestions)}"
        super().__init__(msg)


class FilePermissionError(FileError):
    """ 
    Exception raised when there's a permission error accessing a file.
    """
    def __init__(self, file_path, operation="read"):
        self.file_path = file_path
        self.operation = operation
        msg = f"Permission denied when trying to {operation} file: {file_path}"
        super().__init__(msg)


class FileCorruptionError(FileError):
    """ 
    Exception raised when a file is corrupted or unreadable.
    """
    def __init__(self, file_path, reason=None):
        self.file_path = file_path
        self.reason = reason
        msg = f"File is corrupted or unreadable: {file_path}"
        if reason:
            msg += f"\nReason: {reason}"
        super().__init__(msg)


class CompressionError(FileError):
    """ 
    Exception raised when there's an error decompressing a file.
    """
    def __init__(self, file_path, compression_type, reason=None):
        self.file_path = file_path
        self.compression_type = compression_type
        self.reason = reason
        msg = f"Error decompressing {compression_type} file: {file_path}"
        if reason:
            msg += f"\nReason: {reason}"
        super().__init__(msg)


class DataError(CustomException):
    """ 
    Base exception for data-related errors.
    """
    pass


class CSVFormatError(DataError):
    """ 
    Exception raised when a CSV file has an invalid format.
    """
    def __init__(self, file_path, line_number=None, reason=None):
        self.file_path = file_path
        self.line_number = line_number
        self.reason = reason
        msg = f"Invalid CSV format in file: {file_path}"
        if line_number:
            msg += f" at line {line_number}"
        if reason:
            msg += f"\nReason: {reason}"
        super().__init__(msg)


class ColumnMismatchError(DataError):
    """ 
    Exception raised when there's a column mismatch in a CSV file.
    """
    def __init__(self, expected_columns, actual_columns, line_number=None):
        self.expected_columns = expected_columns
        self.actual_columns = actual_columns
        self.line_number = line_number
        msg = f"Column mismatch: expected {expected_columns} columns, got {actual_columns}"
        if line_number:
            msg += f" at line {line_number}"
        super().__init__(msg)


class JoinKeyError(DataError):
    """ 
    Exception raised when there's an error with join keys in csvjoin.
    """
    def __init__(self, key, reason=None):
        self.key = key
        self.reason = reason
        msg = f"Join key error: {key}"
        if reason:
            msg += f"\nReason: {reason}"
        super().__init__(msg)


class SQLError(CustomException):
    """ 
    Exception raised when there's an error with SQL operations in csvsql.
    """
    def __init__(self, query, reason=None):
        self.query = query
        self.reason = reason
        msg = f"SQL error"
        if reason:
            msg += f": {reason}"
        if query:
            msg += f"\nQuery: {query}"
        super().__init__(msg)


class JSONError(CustomException):
    """ 
    Exception raised when there's an error with JSON operations in csvjson.
    """
    def __init__(self, reason=None):
        self.reason = reason
        msg = "JSON error"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


class StatisticsError(CustomException):
    """ 
    Exception raised when there's an error with statistical calculations in csvstat.
    """
    def __init__(self, column, calculation, reason=None):
        self.column = column
        self.calculation = calculation
        self.reason = reason
        msg = f"Statistics error: {calculation} on column {column}"
        if reason:
            msg += f"\nReason: {reason}"
        super().__init__(msg)


class MemoryError(CustomException):
    """ 
    Exception raised when there's a memory-related error, such as when processing large files.
    """
    def __init__(self, reason=None, suggestion=None):
        self.reason = reason
        self.suggestion = suggestion
        msg = "Memory error"
        if reason:
            msg += f": {reason}"
        if suggestion:
            msg += f"\nSuggestion: {suggestion}"
        super().__init__(msg)


class NetworkError(CustomException):
    """ 
    Base exception for network-related errors (for future expansion).
    """
    pass


class TimeoutError(NetworkError):
    """ 
    Exception raised when a network operation times out.
    """
    def __init__(self, operation, timeout=None):
        self.operation = operation
        self.timeout = timeout
        msg = f"Timeout during {operation}"
        if timeout:
            msg += f" after {timeout} seconds"
        super().__init__(msg)


class ConnectionError(NetworkError):
    """ 
    Exception raised when there's a connection error.
    """
    def __init__(self, host, port=None, reason=None):
        self.host = host
        self.port = port
        self.reason = reason
        msg = f"Connection error to {host}"
        if port:
            msg += f":{port}"
        if reason:
            msg += f"\nReason: {reason}"
        super().__init__(msg)
