"""
AppConfig for core_doctype.testdoctype application.
"""
from django.apps import AppConfig


class TestdoctypeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core_doctype.testdoctype'
    verbose_name = 'Test Document Type'

    def ready(self):
        """Initialize app."""
        pass
