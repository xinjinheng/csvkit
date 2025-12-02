#!/usr/bin/env python


class CustomException(Exception):
    """
    A base exception that handles pretty-printing errors for command-line tools.
    """

    def __init__(self, msg, suggestion=None):
        self.msg = msg
        self.suggestion = suggestion

    def __unicode__(self):
        if self.suggestion:
            return f"{self.msg}\nSuggestion: {self.suggestion}"
        return self.msg

    def __str__(self):
        if self.suggestion:
            return f"{self.msg}\nSuggestion: {self.suggestion}"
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
        suggestion = f'Check that the value conforms to the expected {normal_type} format'
        super().__init__(msg, suggestion)


class RequiredHeaderError(CustomException):
    """
    Exception raised when an operation requires a CSV file to have a header row.
    """
    pass

class FileNotFoundError(CustomException):
    """
    Exception raised when a specified file cannot be found.
    """
    def __init__(self, path):
        self.path = path
        msg = f'File not found: {path}'
        suggestion = 'Verify the file path is correct or check for typos'
        super().__init__(msg, suggestion)

class FilePermissionError(CustomException):
    """
    Exception raised when there are insufficient permissions to access a file.
    """
    def __init__(self, path):
        self.path = path
        msg = f'Permission denied: Unable to access {path}'
        suggestion = 'Check your file permissions and try running with appropriate privileges'
        super().__init__(msg, suggestion)

class FileCorruptionError(CustomException):
    """
    Exception raised when a file appears to be corrupted or malformed.
    """
    def __init__(self, path, reason=None):
        self.path = path
        if reason:
            msg = f'File {path} is corrupted: {reason}'
        else:
            msg = f'File {path} is corrupted'
        suggestion = 'Verify the file is not damaged and is in the correct format'
        super().__init__(msg, suggestion)

class CompressionError(CustomException):
    """
    Exception raised when decompressing a compressed file fails.
    """
    def __init__(self, path, reason=None):
        self.path = path
        if reason:
            msg = f'Failed to decompress {path}: {reason}'
        else:
            msg = f'Failed to decompress {path}'
        suggestion = 'Verify the file is a valid compressed archive and not corrupted'
        super().__init__(msg, suggestion)

class DataFormatError(CustomException):
    """
    Exception raised when data is not in the expected format.
    """
    def __init__(self, message, line_number=None):
        if line_number:
            msg = f'Data format error on line {line_number}: {message}'
        else:
            msg = f'Data format error: {message}'
        suggestion = 'Check the input data for formatting issues'
        super().__init__(msg, suggestion)

class FieldMismatchError(CustomException):
    """
    Exception raised when the number of fields in a row does not match the header.
    """
    def __init__(self, line_number, expected, found):
        self.line_number = line_number
        self.expected = expected
        self.found = found
        msg = f'Field count mismatch on line {line_number}: Expected {expected} fields, found {found}'
        suggestion = f'Check line {line_number} for missing or extra delimiters'
        super().__init__(msg, suggestion)

class JoinKeyError(CustomException):
    """
    Exception raised when a specified join key does not exist in one or more files.
    """
    def __init__(self, key, missing_from):
        self.key = key
        self.missing_from = missing_from
        msg = f'Join key "{key}" not found in: {missing_from}'
        suggestion = 'Verify the join key exists in all files being joined'
        super().__init__(msg, suggestion)

class SQLParseError(CustomException):
    """
    Exception raised when parsing SQL fails.
    """
    def __init__(self, query, reason=None):
        self.query = query
        if reason:
            msg = f'Failed to parse SQL query: {reason}'
        else:
            msg = f'Failed to parse SQL query'
        suggestion = 'Check the SQL syntax for errors'
        super().__init__(msg, suggestion)

class DatabaseError(CustomException):
    """
    Exception raised when a database operation fails.
    """
    def __init__(self, operation, reason=None):
        self.operation = operation
        if reason:
            msg = f'Database {operation} failed: {reason}'
        else:
            msg = f'Database {operation} failed'
        suggestion = 'Check your database connection and credentials'
        super().__init__(msg, suggestion)

class JSONError(CustomException):
    """
    Exception raised when JSON parsing or serialization fails.
    """
    def __init__(self, reason=None):
        if reason:
            msg = f'JSON processing error: {reason}'
        else:
            msg = f'JSON processing error'
        suggestion = 'Check that the JSON is well-formed and does not contain circular references'
        super().__init__(msg, suggestion)

class MemoryLimitError(CustomException):
    """
    Exception raised when data processing exceeds memory limits.
    """
    def __init__(self, limit=None):
        if limit:
            msg = f'Memory limit exceeded: {limit} bytes'
        else:
            msg = f'Memory limit exceeded'
        suggestion = 'Try processing the file in chunks or increasing the memory limit'
        super().__init__(msg, suggestion)
