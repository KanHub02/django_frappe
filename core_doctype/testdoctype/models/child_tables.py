"""
Child table models for TestDocument.
"""
from django.db import models
from core_doctype.testdoctype.models.document import TestDocument


class TestDocumentRow(models.Model):
    """
    Child table for TestDocument.
    Represents line items in the document.
    """

    parent = models.ForeignKey(
        TestDocument,
        on_delete=models.CASCADE,
        related_name='rows',
    )
    
    # Row fields
    item_name = models.CharField(max_length=255)
    quantity = models.IntegerField(default=1)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    
    # Metadata
    row_index = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'testdoctype'
        db_table = 'core_doctype_testdocument_row'
        ordering = ['row_index']

    def __str__(self):
        return f"{self.parent.name} - {self.item_name}"

    @property
    def line_total(self):
        """Calculate line total: quantity * value."""
        return self.quantity * self.value
