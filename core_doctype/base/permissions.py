"""
Permission management for DocType documents.
"""
from django.contrib.auth.models import User
from core_doctype.utils.exceptions import PermissionError


class PermissionManager:
    """
    Manages user permissions for document operations.
    Implements role-based and document-level access control.
    """

    # Default permissions by role
    ROLE_PERMISSIONS = {
        'admin': {
            'read': True,
            'write': True,
            'submit': True,
            'cancel': True,
        },
        'editor': {
            'read': True,
            'write': True,
            'submit': True,
            'cancel': True,
        },
        'viewer': {
            'read': True,
            'write': False,
            'submit': False,
            'cancel': False,
        },
        'guest': {
            'read': False,
            'write': False,
            'submit': False,
            'cancel': False,
        },
    }

    def __init__(self, role_permissions=None):
        """
        Initialize PermissionManager with custom role permissions if provided.

        Args:
            role_permissions (dict): Custom role-based permissions mapping
        """
        self.role_permissions = role_permissions or self.ROLE_PERMISSIONS.copy()

    def get_user_role(self, user):
        """
        Determine user's role based on groups and permissions.

        Args:
            user (User): Django User instance

        Returns:
            str: User's role ('admin', 'editor', 'viewer', or 'guest')
        """
        if not user or not user.is_authenticated:
            return 'guest'

        if user.is_superuser or user.groups.filter(name='admin').exists():
            return 'admin'

        if user.groups.filter(name='editor').exists():
            return 'editor'

        if user.groups.filter(name='viewer').exists():
            return 'viewer'

        return 'guest'

    def can_read(self, user, doc):
        """
        Check if user can read document.

        Args:
            user (User): User attempting operation
            doc: Document instance

        Returns:
            bool: True if user can read document
        """
        role = self.get_user_role(user)
        return self.role_permissions.get(role, {}).get('read', False)

    def can_write(self, user, doc):
        """
        Check if user can write/edit document.
        Additional check: only author or admin can edit.

        Args:
            user (User): User attempting operation
            doc: Document instance

        Returns:
            bool: True if user can write document
        """
        if doc.status != 'Draft':
            return False

        role = self.get_user_role(user)
        has_permission = self.role_permissions.get(role, {}).get('write', False)

        # Only creator or admin can edit
        if not has_permission:
            return False

        if role != 'admin' and doc.created_by != user:
            return False

        return True

    def can_submit(self, user, doc):
        """
        Check if user can submit document.

        Args:
            user (User): User attempting operation
            doc: Document instance

        Returns:
            bool: True if user can submit document
        """
        if doc.status != 'Draft':
            return False

        role = self.get_user_role(user)
        return self.role_permissions.get(role, {}).get('submit', False)

    def can_cancel(self, user, doc):
        """
        Check if user can cancel document.
        Only admin or submitter can cancel.

        Args:
            user (User): User attempting operation
            doc: Document instance

        Returns:
            bool: True if user can cancel document
        """
        if doc.status != 'Submitted':
            return False

        role = self.get_user_role(user)
        has_permission = self.role_permissions.get(role, {}).get('cancel', False)

        if not has_permission:
            return False

        # Only submitter or admin can cancel
        if role != 'admin' and doc.submitted_by != user:
            return False

        return True

    def assert_can_read(self, user, doc):
        """Raise PermissionError if user cannot read document."""
        if not self.can_read(user, doc):
            raise PermissionError(f"User {user.username} cannot read {doc.doctype} {doc.name}")

    def assert_can_write(self, user, doc):
        """Raise PermissionError if user cannot write document."""
        if not self.can_write(user, doc):
            raise PermissionError(f"User {user.username} cannot write {doc.doctype} {doc.name}")

    def assert_can_submit(self, user, doc):
        """Raise PermissionError if user cannot submit document."""
        if not self.can_submit(user, doc):
            raise PermissionError(f"User {user.username} cannot submit {doc.doctype} {doc.name}")

    def assert_can_cancel(self, user, doc):
        """Raise PermissionError if user cannot cancel document."""
        if not self.can_cancel(user, doc):
            raise PermissionError(f"User {user.username} cannot cancel {doc.doctype} {doc.name}")
