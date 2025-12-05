"""
Permissions for TestDocument.
"""
from core_doctype.base.permissions import PermissionManager


class TestDocumentPermissions(PermissionManager):
    """
    Custom permissions for TestDocument.
    Extends base permissions with TestDocument-specific rules.
    """

    # Role-based permissions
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

    def __init__(self):
        super().__init__(role_permissions=self.ROLE_PERMISSIONS)

    def can_write(self, user, doc):
        """
        Override: Can write if Draft and is author/admin.
        """
        if doc.status != 'Draft':
            return False

        role = self.get_user_role(user)
        has_permission = self.ROLE_PERMISSIONS.get(role, {}).get('write', False)

        if not has_permission:
            return False

        # Only creator or admin can edit
        if role != 'admin' and doc.created_by != user:
            return False

        return True
