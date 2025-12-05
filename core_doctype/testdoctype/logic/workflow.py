"""
Workflow for TestDocument.
"""
from core_doctype.base.workflow import WorkflowManager


class TestDocumentWorkflow(WorkflowManager):
    """
    Custom workflow for TestDocument.
    Extends base workflow with TestDocument-specific rules.
    """

    TRANSITIONS = {
        'Draft': ['Submitted'],
        'Submitted': ['Cancelled'],
        'Cancelled': ['Draft'],  # Allow amend
    }

    def __init__(self):
        super().__init__(transitions=self.TRANSITIONS)

    def can_submit(self, document):
        """
        Additional business logic for submission.
        
        Args:
            document: TestDocument instance
            
        Returns:
            bool: True if document can be submitted
        """
        # Check document has required fields
        if not document.title:
            return False

        # Check document has rows
        if hasattr(document, 'rows') and document.rows.count() == 0:
            return False

        return True

    def can_cancel(self, document):
        """
        Additional business logic for cancellation.
        
        Args:
            document: TestDocument instance
            
        Returns:
            bool: True if document can be cancelled
        """
        return True
