"""
Custom exception classes for the contact management system.
Provides specific, meaningful exceptions for different error scenarios.
"""

from typing import Optional, Any


class ContactSystemError(Exception):
    """Base exception for all contact system errors."""
    
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[dict] = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}


class DatabaseError(ContactSystemError):
    """Raised when database operations fail."""
    pass


class ConnectionError(DatabaseError):
    """Raised when database connection fails."""
    pass


class QueryError(DatabaseError):
    """Raised when SQL query execution fails."""
    pass


class ValidationError(ContactSystemError):
    """Raised when input validation fails."""
    pass


class ContactNotFoundError(ContactSystemError):
    """Raised when a contact cannot be found."""
    
    def __init__(self, identifier: Any, identifier_type: str = "ID"):
        message = f"Contact not found with {identifier_type}: {identifier}"
        super().__init__(message)
        self.identifier = identifier
        self.identifier_type = identifier_type


class UnitNotFoundError(ContactSystemError):
    """Raised when a unit cannot be found."""
    
    def __init__(self, unit_id: int):
        message = f"Unit not found with ID: {unit_id}"
        super().__init__(message)
        self.unit_id = unit_id


class DuplicateEntryError(ContactSystemError):
    """Raised when attempting to create a duplicate entry."""
    pass


class PermissionError(ContactSystemError):
    """Raised when user lacks permissions for an operation."""
    pass


class InvalidEmailError(ValidationError):
    """Raised when email format or domain is invalid."""
    
    def __init__(self, email: str, reason: str = "Invalid format"):
        message = f"Invalid email '{email}': {reason}"
        super().__init__(message)
        self.email = email
        self.reason = reason


class InvalidPhoneNumberError(ValidationError):
    """Raised when phone number format is invalid."""
    
    def __init__(self, phone_number: str, reason: str = "Invalid format"):
        message = f"Invalid phone number '{phone_number}': {reason}"
        super().__init__(message)
        self.phone_number = phone_number
        self.reason = reason


class TransactionError(DatabaseError):
    """Raised when database transaction fails."""
    
    def __init__(self, operation: str, original_error: Exception):
        message = f"Transaction failed during {operation}: {str(original_error)}"
        super().__init__(message)
        self.operation = operation
        self.original_error = original_error
