"""
Validators for TestDocument business logic.
"""
from core_doctype.utils.exceptions import ValidationError


def validate_document_title(doc):
    """Validate document title."""
    if not doc.title or not doc.title.strip():
        raise ValidationError("Title is required")


def validate_amount(doc):
    """Validate amount is positive."""
    if doc.amount < 0:
        raise ValidationError("Amount must be non-negative")


def validate_rows(doc):
    """Validate document has rows."""
    if doc.status == 'Draft' and hasattr(doc, 'rows'):
        # Only require rows when submitted
        pass
    elif doc.status == 'Submitted' and hasattr(doc, 'rows'):
        if doc.rows.count() == 0:
            raise ValidationError("Submitted document must have at least one row")


def validate_row_values(doc):
    """Validate all row values are valid."""
    if not hasattr(doc, 'rows'):
        return

    for row in doc.rows.all():
        if row.quantity <= 0:
            raise ValidationError(f"Row {row.item_name}: quantity must be positive")
        if row.value < 0:
            raise ValidationError(f"Row {row.item_name}: value must be non-negative")
