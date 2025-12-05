"""
DocType Framework - Django DocType implementation similar to Frappe/ERPNext.
"""

__version__ = '0.1.0'
__all__ = ['BaseDoctype', 'WorkflowManager', 'PermissionManager']

def __getattr__(name):
    """Lazy imports."""
    if name == 'BaseDoctype':
        from core_doctype.base.document import BaseDoctype
        return BaseDoctype
    elif name == 'WorkflowManager':
        from core_doctype.base.workflow import WorkflowManager
        return WorkflowManager
    elif name == 'PermissionManager':
        from core_doctype.base.permissions import PermissionManager
        return PermissionManager
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
