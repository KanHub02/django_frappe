"""
Code generation for dynamic DocTypes.
Generates Python files with models, serializers, and views.
"""
import logging
import os
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)


class CodeGenerator:
    """Generate Python code files for dynamic DocTypes."""

    @staticmethod
    def get_doctypes_module_path(app_name: str = None) -> Path:
        """Get or create the app-specific dynamic doctype module path.
        
        Args:
            app_name: Optional Django app name (defaults to 'default')
            
        Returns:
            Path to the dynamic_doctype directory for the app
        """
        if not app_name:
            app_name = 'default'
        
        app_path = Path(settings.BASE_DIR) / app_name / 'dynamic_doctype'
        app_path.mkdir(parents=True, exist_ok=True)
        
        # Create __init__.py if it doesn't exist
        init_file = app_path / '__init__.py'
        if not init_file.exists():
            init_file.write_text('')
        
        return app_path

    @staticmethod
    def generate_model_code(meta_doctype) -> str:
        """
        Generate Python code for model class.
        
        Args:
            meta_doctype: MetaDoctype instance
            
        Returns:
            str: Python code for the model
        """
        doctype_name = meta_doctype.name
        doctype_label = meta_doctype.label
        fields = meta_doctype.get_fields()
        
        # Start building the code
        code = f'''"""
Auto-generated model for {doctype_label} ({doctype_name}).
Generated at: {meta_doctype.last_generated}
"""
from django.db import models
from core_doctype.base.document import BaseDoctype


class {doctype_name}(BaseDoctype):
    """
    {doctype_label}
    
    Description: {meta_doctype.description or "Auto-generated DocType"}
    """
    
'''
        
        # Add field definitions
        for field in fields:
            if field.fieldtype == 'ChildTable':
                # Skip child tables - they'll be defined separately
                continue
            
            field_code = CodeGenerator._generate_field_code(field)
            code += field_code
        
        # Add Meta class
        code += f'''
    class Meta:
        app_label = 'dynamic_doctypes'
        db_table = '{meta_doctype.name.lower()}'
        verbose_name = '{doctype_label}'
        verbose_name_plural = '{doctype_label}'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{{{doctype_name} - {{self.name}}}}"
    
    def __repr__(self):
        return f"<{doctype_name}(id={{self.id}}, name={{self.name}})>"
'''
        
        return code

    @staticmethod
    def _generate_field_code(meta_field) -> str:
        """Generate Django field definition code."""
        fieldname = meta_field.fieldname
        fieldtype = meta_field.fieldtype
        label = meta_field.label
        required = meta_field.required
        read_only = meta_field.read_only
        
        # Build field kwargs
        kwargs = []
        kwargs.append(f"verbose_name='{label}'")
        
        if not required:
            kwargs.append("null=True")
            kwargs.append("blank=True")
        else:
            kwargs.append("blank=False")
        
        if read_only:
            kwargs.append("editable=False")
        
        # Parse fieldtype to Django field
        if fieldtype == 'Text':
            kwargs.append("max_length=255")
            field_type = "models.CharField"
        elif fieldtype == 'LongText':
            field_type = "models.TextField"
        elif fieldtype == 'Int':
            field_type = "models.IntegerField"
        elif fieldtype == 'Float':
            field_type = "models.FloatField"
        elif fieldtype == 'Decimal':
            field_type = "models.DecimalField"
            kwargs.append("max_digits=12")
            kwargs.append("decimal_places=2")
        elif fieldtype == 'Boolean':
            kwargs.append("default=False")
            field_type = "models.BooleanField"
        elif fieldtype == 'Date':
            field_type = "models.DateField"
        elif fieldtype == 'DateTime':
            field_type = "models.DateTimeField"
        elif fieldtype == 'Time':
            field_type = "models.TimeField"
        elif fieldtype == 'Email':
            kwargs.append("max_length=255")
            field_type = "models.EmailField"
        elif fieldtype == 'URL':
            kwargs.append("max_length=500")
            field_type = "models.URLField"
        elif fieldtype == 'Select':
            # Handle select options
            if meta_field.options:
                options = meta_field.options.strip().split('\n')
                choices = ', '.join([f"('{opt.strip()}', '{opt.strip()}')" for opt in options])
                kwargs.append(f"choices=[{choices}]")
            kwargs.append("max_length=255")
            field_type = "models.CharField"
        elif fieldtype == 'JSON':
            kwargs.append("default=dict")
            field_type = "models.JSONField"
        else:
            # Default to CharField
            kwargs.append("max_length=255")
            field_type = "models.CharField"
        
        kwargs_str = ', '.join(kwargs)
        return f"    {fieldname} = {field_type}({kwargs_str})\n"

    @staticmethod
    def generate_serializer_code(meta_doctype) -> str:
        """
        Generate DRF serializer code.
        
        Args:
            meta_doctype: MetaDoctype instance
            
        Returns:
            str: Python code for the serializer
        """
        doctype_name = meta_doctype.name
        doctype_label = meta_doctype.label
        fields = [f.fieldname for f in meta_doctype.get_fields()]
        
        fields_str = '\n        '.join([f"'{field}'," for field in fields])
        
        code = f'''"""
Auto-generated serializer for {doctype_label} ({doctype_name}).
"""
from rest_framework import serializers
from dynamic_doctypes.models import {doctype_name}


class {doctype_name}Serializer(serializers.ModelSerializer):
    """DRF Serializer for {doctype_label}"""
    
    class Meta:
        model = {doctype_name}
        fields = [
            {fields_str}
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'submitted_at']
'''
        
        return code

    @staticmethod
    def generate_viewset_code(meta_doctype) -> str:
        """
        Generate DRF ViewSet code.
        
        Args:
            meta_doctype: MetaDoctype instance
            
        Returns:
            str: Python code for the viewset
        """
        doctype_name = meta_doctype.name
        doctype_label = meta_doctype.label
        
        code = f'''"""
Auto-generated ViewSet for {doctype_label} ({doctype_name}).
"""
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from dynamic_doctypes.models import {doctype_name}
from dynamic_doctypes.serializers import {doctype_name}Serializer


class {doctype_name}ViewSet(viewsets.ModelViewSet):
    """ViewSet for {doctype_label}"""
    
    queryset = {doctype_name}.objects.all()
    serializer_class = {doctype_name}Serializer
    
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Submit the document."""
        obj = self.get_object()
        try:
            obj.submit()
            return Response({{"status": "Document submitted"}})
        except Exception as e:
            return Response({{"error": str(e)}}, status=400)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel the document."""
        obj = self.get_object()
        try:
            obj.cancel()
            return Response({{"status": "Document cancelled"}})
        except Exception as e:
            return Response({{"error": str(e)}}, status=400)
    
    @action(detail=True, methods=['post'])
    def amend(self, request, pk=None):
        """Amend the document."""
        obj = self.get_object()
        try:
            amended = obj.amend()
            serializer = self.get_serializer(amended)
            return Response(serializer.data)
        except Exception as e:
            return Response({{"error": str(e)}}, status=400)
'''
        
        return code

    @staticmethod
    def save_model_file(meta_doctype, model_code: str):
        """
        Save generated model code to file.
        Structure: {app}/dynamic_doctype/models/{doctype}.py
        
        Args:
            meta_doctype: MetaDoctype instance
            model_code: Generated Python code
        """
        app_name = meta_doctype.app or 'default'
        module_path = CodeGenerator.get_doctypes_module_path(app_name)
        file_path = module_path / 'models' / f'{meta_doctype.name.lower()}.py'
        
        # Create models directory
        models_dir = module_path / 'models'
        models_dir.mkdir(exist_ok=True)
        
        # Create __init__.py in models
        models_init = models_dir / '__init__.py'
        if not models_init.exists():
            models_init.write_text('')
        
        # Write the file
        file_path.write_text(model_code)
        logger.info(f"✓ Generated model file: {file_path}")

    @staticmethod
    def save_serializer_file(meta_doctype, serializer_code: str):
        """Save generated serializer code to file.
        Structure: {app}/dynamic_doctype/serializers/{doctype}.py"""
        app_name = meta_doctype.app or 'default'
        module_path = CodeGenerator.get_doctypes_module_path(app_name)
        file_path = module_path / 'serializers' / f'{meta_doctype.name.lower()}.py'
        
        # Create serializers directory
        serializers_dir = module_path / 'serializers'
        serializers_dir.mkdir(exist_ok=True)
        
        # Create __init__.py in serializers
        serializers_init = serializers_dir / '__init__.py'
        if not serializers_init.exists():
            serializers_init.write_text('')
        
        # Write the file
        file_path.write_text(serializer_code)
        logger.info(f"✓ Generated serializer file: {file_path}")# Write the file
        file_path.write_text(serializer_code)
        logger.info(f"✓ Generated serializer file: {file_path}")

    @staticmethod
    def save_viewset_file(meta_doctype, viewset_code: str):
        """Save generated viewset code to file.
        Structure: {app}/dynamic_doctype/views/{doctype}.py"""
        app_name = meta_doctype.app or 'default'
        module_path = CodeGenerator.get_doctypes_module_path(app_name)
        file_path = module_path / 'views' / f'{meta_doctype.name.lower()}.py'
        
        # Create views directory
        views_dir = module_path / 'views'
        views_dir.mkdir(exist_ok=True)
        
        # Create __init__.py in views
        views_init = views_dir / '__init__.py'
        if not views_init.exists():
            views_init.write_text('')
        
        # Write the file
        file_path.write_text(viewset_code)
        logger.info(f"✓ Generated viewset file: {file_path}")

    @staticmethod
    def generate_all_code(meta_doctype):
        """
        Generate all code files for a DocType.
        
        Args:
            meta_doctype: MetaDoctype instance
        """
        logger.info(f"Generating code files for: {meta_doctype.name}")
        
        try:
            # Generate model
            model_code = CodeGenerator.generate_model_code(meta_doctype)
            CodeGenerator.save_model_file(meta_doctype, model_code)
            
            # Generate serializer
            serializer_code = CodeGenerator.generate_serializer_code(meta_doctype)
            CodeGenerator.save_serializer_file(meta_doctype, serializer_code)
            
            # Generate viewset
            viewset_code = CodeGenerator.generate_viewset_code(meta_doctype)
            CodeGenerator.save_viewset_file(meta_doctype, viewset_code)
            
            logger.info(f"✓ All code files generated for: {meta_doctype.name}")
            return True
        except Exception as e:
            logger.error(f"✗ Error generating code files: {str(e)}")
            return False
