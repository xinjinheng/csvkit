#!/usr/bin/env python


class CustomException(Exception):
    """
    A base exception that handles pretty-printing errors for command-line tools.
    """

    def __init__(self, msg):
        self.msg = msg

    def __unicode__(self):
        return self.msg

    def __str__(self):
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
    def __init__(self, file_path):
        msg = f'File not found: {file_path}'
        super().__init__(msg)


class FilePermissionError(FileError):
    """
    Exception raised when there is a permission error accessing a file.
    """
    def __init__(self, file_path):
        msg = f'Permission denied when accessing file: {file_path}'
        super().__init__(msg)


class FileCorruptionError(FileError):
    """
    Exception raised when a file is corrupted or unreadable.
    """
    def __init__(self, file_path, reason=None):
        if reason:
            msg = f'File is corrupted or unreadable: {file_path} ({reason})'
        else:
            msg = f'File is corrupted or unreadable: {file_path}'
        super().__init__(msg)


class CompressionError(FileError):
    """
    Exception raised when there is an error decompressing a file.
    """
    def __init__(self, file_path, reason=None):
        if reason:
            msg = f'Error decompressing file: {file_path} ({reason})'
        else:
            msg = f'Error decompressing file: {file_path}'
        super().__init__(msg)


class DataError(CustomException):
    """
    Base exception for data-related errors.
    """
    pass


class DataFormatError(DataError):
    """
    Exception raised when data is in an invalid format.
    """
    def __init__(self, reason=None):
        if reason:
            msg = f'Data format error: {reason}'
        else:
            msg = 'Data format error'
        super().__init__(msg)


class ColumnMismatchError(DataError):
    """
    Exception raised when there is a mismatch in the number of columns in a CSV file.
    """
    def __init__(self, expected, actual, line_number=None):
        if line_number:
            msg = f'Column mismatch error on line {line_number}: expected {expected} columns, got {actual}'
        else:
            msg = f'Column mismatch error: expected {expected} columns, got {actual}'
        super().__init__(msg)


class DataTypeConversionError(DataError):
    """
    Exception raised when there is an error converting data to a specific type.
    """
    def __init__(self, value, target_type, reason=None):
        if reason:
            msg = f'Failed to convert value "{value}" to type {target_type}: {reason}'
        else:
            msg = f'Failed to convert value "{value}" to type {target_type}'
        super().__init__(msg)


class JoinKeyError(DataError):
    """
    Exception raised when there is an error with a join key in csvjoin.
    """
    def __init__(self, key, reason=None):
        if reason:
            msg = f'Join key error for key "{key}": {reason}'
        else:
            msg = f'Join key error for key "{key}"' 
        super().__init__(msg)


class SQLSyntaxError(DataError):
    """
    Exception raised when there is an error in SQL syntax in csvsql.
    """
    def __init__(self, reason=None):
        if reason:
            msg = f'SQL syntax error: {reason}'
        else:
            msg = 'SQL syntax error'
        super().__init__(msg)


class JSONFormatError(DataError):
    """
    Exception raised when there is an error in JSON format in csvjson.
    """
    def __init__(self, reason=None):
        if reason:
            msg = f'JSON format error: {reason}'
        else:
            msg = 'JSON format error'
        super().__init__(msg)


class NetworkError(CustomException):
    """
    Base exception for network-related errors (for future expansion).
    """
    pass


class NetworkTimeoutError(NetworkError):
    """
    Exception raised when a network operation times out.
    """
    def __init__(self, reason=None):
        if reason:
            msg = f'Network timeout error: {reason}'
        else:
            msg = 'Network timeout error'
        super().__init__(msg)


class NetworkConnectionError(NetworkError):
    """
    Exception raised when there is an error connecting to a network resource.
    """
    def __init__(self, reason=None):
        if reason:
            msg = f'Network connection error: {reason}'
        else:
            msg = 'Network connection error'
        super().__init__(msg)
