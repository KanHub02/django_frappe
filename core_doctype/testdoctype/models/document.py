"""
TestDocument model - example DocType implementation.
"""
from django.db import models
from core_doctype.base import BaseDoctype


class TestDocument(BaseDoctype):
    """
    Example document implementing BaseDoctype.
    Demonstrates core functionality: lifecycle, child tables, validation.
    """

    # Document-specific fields
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    owner = models.CharField(max_length=255, blank=True)

    class Meta:
        app_label = 'testdoctype'
        db_table = 'core_doctype_testdocument'

    def before_validate(self):
        """Hook: before validation."""
        # Normalize title
        if self.title:
            self.title = self.title.strip()

    def validate(self):
        """Hook: validation logic."""
        # Check title is not empty
        if not self.title or not self.title.strip():
            from core_doctype.utils.exceptions import ValidationError
            raise ValidationError("Title is required")

        # Check amount is positive
        if self.amount < 0:
            from core_doctype.utils.exceptions import ValidationError
            raise ValidationError("Amount must be non-negative")

    def before_save(self):
        """Hook: before save."""
        # Set owner if not set
        if not self.owner and self.created_by:
            self.owner = self.created_by.username

    def after_save(self):
        """Hook: after save."""
        # Could trigger events here
        pass

    def before_submit(self):
        """Hook: before submit."""
        # Ensure at least one row exists
        if self.rows.count() == 0:
            from core_doctype.utils.exceptions import ValidationError
            raise ValidationError("Document must have at least one row")

    def on_submit(self):
        """Hook: on submit."""
        # Log submission event
        from core_doctype.testdoctype.logic.events import on_document_submit
        on_document_submit(self)

    def on_cancel(self):
        """Hook: on cancel."""
        from core_doctype.testdoctype.logic.events import on_document_cancel
        on_document_cancel(self)

    def __str__(self):
        return f"TestDocument - {self.title}"

    @property
    def total_value(self):
        """Calculate total value from all rows."""
        return sum(row.line_total for row in self.rows.all())
