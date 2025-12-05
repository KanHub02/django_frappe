"""
Workflow management for DocType documents.
"""
from core_doctype.utils.exceptions import InvalidTransition


class WorkflowManager:
    """
    Manages workflow transitions and state validation for documents.
    """

    # Default workflow: Draft -> Submitted -> Cancelled
    DEFAULT_TRANSITIONS = {
        'Draft': ['Submitted'],
        'Submitted': ['Cancelled'],
        'Cancelled': ['Draft'],  # Allow amend
    }

    def __init__(self, transitions=None):
        """
        Initialize WorkflowManager with custom transitions if provided.

        Args:
            transitions (dict): Mapping of states to allowed next states.
                               If None, uses DEFAULT_TRANSITIONS.
        """
        self.transitions = transitions or self.DEFAULT_TRANSITIONS.copy()

    def is_valid_transition(self, current_state, new_state):
        """
        Check if transition from current_state to new_state is allowed.

        Args:
            current_state (str): Current document status
            new_state (str): Desired document status

        Returns:
            bool: True if transition is allowed
        """
        if current_state not in self.transitions:
            return False
        return new_state in self.transitions[current_state]

    def apply(self, document, new_state, user=None):
        """
        Apply state transition to document with validation.

        Args:
            document: The document instance
            new_state (str): Target state
            user: User performing the transition

        Raises:
            InvalidTransition: If transition is not allowed
        """
        current_state = document.status

        if not self.is_valid_transition(current_state, new_state):
            allowed = self.transitions.get(current_state, [])
            raise InvalidTransition(
                f"Cannot transition from '{current_state}' to '{new_state}'. "
                f"Allowed transitions: {allowed}"
            )

        # Execute specific state transition logic
        if new_state == 'Submitted':
            document.submit(user=user)
        elif new_state == 'Cancelled':
            document.cancel(user=user)
        elif new_state == 'Draft':
            # Amend operation
            document.amend()
        else:
            # Generic state change
            document.status = new_state
            document.save()

    def get_allowed_transitions(self, current_state):
        """
        Get list of allowed transitions from current state.

        Args:
            current_state (str): Current document status

        Returns:
            list: Allowed target states
        """
        return self.transitions.get(current_state, [])
