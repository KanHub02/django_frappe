"""
Models module for testdoctype.
"""
from core_doctype.testdoctype.models.document import TestDocument
from core_doctype.testdoctype.models.child_tables import TestDocumentRow

__all__ = ['TestDocument', 'TestDocumentRow']
