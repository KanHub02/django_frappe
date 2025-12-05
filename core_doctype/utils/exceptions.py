"""
Custom exceptions for DocType framework.
"""


class DocTypeException(Exception):
    """Base exception for DocType framework."""
    pass


class ValidationError(DocTypeException):
    """Raised when document validation fails."""
    pass


class WorkflowError(DocTypeException):
    """Raised when workflow transition is invalid."""
    pass


class PermissionError(DocTypeException):
    """Raised when user lacks permission for operation."""
    pass


class InvalidTransition(WorkflowError):
    """Raised when attempting invalid workflow transition."""
    pass


class DuplicateNameError(DocTypeException):
    """Raised when trying to create document with duplicate name."""
    pass
