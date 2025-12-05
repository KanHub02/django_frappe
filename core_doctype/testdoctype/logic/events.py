"""
Event handlers for TestDocument lifecycle.
"""
import logging

logger = logging.getLogger(__name__)


def on_document_submit(doc):
    """
    Called when document is submitted.
    
    Args:
        doc: TestDocument instance
    """
    logger.info(f"Document submitted: {doc.doctype} {doc.name}")
    # Could trigger integrations, webhooks, etc.


def on_document_cancel(doc):
    """
    Called when document is cancelled.
    
    Args:
        doc: TestDocument instance
    """
    logger.info(f"Document cancelled: {doc.doctype} {doc.name}")
    # Could trigger notifications, reversals, etc.


def on_document_save(doc):
    """
    Called after document save.
    
    Args:
        doc: TestDocument instance
    """
    logger.info(f"Document saved: {doc.doctype} {doc.name}")


def on_row_insert(row):
    """
    Called when row is inserted.
    
    Args:
        row: TestDocumentRow instance
    """
    logger.info(f"Row inserted in {row.parent.name}: {row.item_name}")


def on_row_update(row):
    """
    Called when row is updated.
    
    Args:
        row: TestDocumentRow instance
    """
    logger.info(f"Row updated in {row.parent.name}: {row.item_name}")
