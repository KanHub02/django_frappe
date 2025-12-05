"""
DoctypeBuilder - dynamically generates Django models from MetaDoctype definitions.
"""
import logging
from typing import Type, Dict, Any
from django.db import models
from django.apps import apps
from core_doctype.base.document import BaseDoctype
from core_doctype.builder.registry import DoctypeRegistry
from core_doctype.builder.codegen import CodeGenerator
from core_doctype.builder.metadata import JSONMetadataStorage

logger = logging.getLogger(__name__)


class DoctypeBuilder:
    """
    Builds Django model classes dynamically from MetaDoctype definitions.
    Generated models inherit from BaseDoctype and support all lifecycle hooks.
    """

    @staticmethod
    def build_model(meta_doctype) -> Type:
        """
        Build a Django model class from MetaDoctype definition.

        Args:
            meta_doctype: MetaDoctype instance

        Returns:
            Type: Generated Django model class
        """
        doctype_name = meta_doctype.name
        doctype_label = meta_doctype.label

        logger.info(f"Building model for DocType: {doctype_name}")

        # Build field definitions
        field_definitions = DoctypeBuilder._build_fields(meta_doctype)

        # Add Meta class
        meta_attrs = {
            'app_label': 'meta',
            'db_table': f'core_doctype_dynamic_{doctype_name}',
            'verbose_name': doctype_label,
            'verbose_name_plural': doctype_label,
        }

        field_definitions['Meta'] = type('Meta', (), meta_attrs)
        field_definitions['__module__'] = 'core_doctype.builder.dynamic_models'

        # Create model class
        model_class = type(
            doctype_name,
            (BaseDoctype,),
            field_definitions,
        )

        logger.info(f"Generated model class: {model_class.__name__}")

        return model_class

    @staticmethod
    def _build_fields(meta_doctype) -> Dict[str, Any]:
        """
        Build field definitions from MetaFields.

        Args:
            meta_doctype: MetaDoctype instance

        Returns:
            Dict: Field definitions for the model
        """
        fields = {}

        # Get all non-deleted fields
        meta_fields = meta_doctype.get_fields()

        for meta_field in meta_fields:
            if meta_field.fieldtype == 'ChildTable':
                # Skip child table fields - they'll be added separately
                continue

            field_instance = DoctypeBuilder._create_django_field(meta_field)
            fields[meta_field.fieldname] = field_instance

        return fields

    @staticmethod
    def _create_django_field(meta_field) -> models.Field:
        """
        Create a Django field instance from MetaField.

        Args:
            meta_field: MetaField instance

        Returns:
            models.Field: Django field instance
        """
        fieldtype = meta_field.fieldtype
        fieldname = meta_field.fieldname

        # Common field kwargs
        field_kwargs = {
            'blank': not meta_field.required,
            'null': not meta_field.required,
        }

        # Type-specific fields
        if fieldtype == 'Text':
            field_kwargs['max_length'] = 255
            return models.CharField(**field_kwargs)

        elif fieldtype == 'LongText':
            return models.TextField(**field_kwargs)

        elif fieldtype == 'Int':
            return models.IntegerField(**field_kwargs)

        elif fieldtype == 'Float' or fieldtype == 'Percent':
            field_kwargs['max_digits'] = 12
            field_kwargs['decimal_places'] = 2
            return models.DecimalField(**field_kwargs)

        elif fieldtype == 'Date':
            return models.DateField(**field_kwargs)

        elif fieldtype == 'Datetime':
            return models.DateTimeField(**field_kwargs)

        elif fieldtype == 'Time':
            return models.TimeField(**field_kwargs)

        elif fieldtype == 'Boolean':
            field_kwargs['default'] = False
            field_kwargs['null'] = False
            field_kwargs['blank'] = False
            return models.BooleanField(**field_kwargs)

        elif fieldtype == 'Select':
            field_kwargs['max_length'] = 255
            # Parse options if provided
            if meta_field.options:
                choices = [
                    (opt.strip(), opt.strip())
                    for opt in meta_field.options.strip().split('\n')
                    if opt.strip()
                ]
                field_kwargs['choices'] = choices
            return models.CharField(**field_kwargs)

        elif fieldtype == 'Link':
            # Link to another DocType
            field_kwargs['max_length'] = 255
            return models.CharField(**field_kwargs)

        elif fieldtype == 'JSON':
            field_kwargs['default'] = dict
            return models.JSONField(**field_kwargs)

        else:
            # Default to CharField
            field_kwargs['max_length'] = 255
            return models.CharField(**field_kwargs)

    @staticmethod
    def build_child_table_model(meta_doctype, parent_model: Type) -> Type:
        """
        Build child table model for a DocType.

        Args:
            meta_doctype: MetaDoctype instance
            parent_model: Parent model class

        Returns:
            Type: Generated child table model class
        """
        child_table_name = meta_doctype.get_child_table_name()
        doctype_name = meta_doctype.name

        logger.info(f"Building child table model: {child_table_name}")

        # Get child table fields
        field_definitions = DoctypeBuilder._build_child_table_fields(meta_doctype)

        # Add parent relationship
        field_definitions['parent'] = models.ForeignKey(
            parent_model,
            on_delete=models.CASCADE,
            related_name='rows',
        )

        # Add standard fields
        field_definitions['row_index'] = models.IntegerField(default=0)
        field_definitions['created_at'] = models.DateTimeField(auto_now_add=True)
        field_definitions['updated_at'] = models.DateTimeField(auto_now=True)

        # Add Meta class
        meta_attrs = {
            'app_label': 'meta',
            'db_table': f'core_doctype_dynamic_{doctype_name}_row',
            'ordering': ['row_index'],
        }

        field_definitions['Meta'] = type('Meta', (), meta_attrs)
        field_definitions['__module__'] = 'core_doctype.builder.dynamic_models'

        # Create model class
        child_model_class = type(
            child_table_name,
            (models.Model,),
            field_definitions,
        )

        logger.info(f"Generated child table model: {child_model_class.__name__}")

        return child_model_class

    @staticmethod
    def _build_child_table_fields(meta_doctype) -> Dict[str, Any]:
        """
        Build field definitions for child table from ChildTable fields.

        Args:
            meta_doctype: MetaDoctype instance

        Returns:
            Dict: Field definitions for child table
        """
        fields = {}

        # Find the ChildTable field to get its sub-fields
        child_table_field = meta_doctype.fields.filter(
            fieldtype='ChildTable',
            deleted=False,
        ).first()

        if not child_table_field:
            # If no explicit child table field, use all non-main fields
            return fields

        # For now, just create basic row structure
        # In advanced implementation, would parse child field definitions
        fields['data'] = models.JSONField(default=dict, blank=True)

        return fields

    @staticmethod
    def register_models(meta_doctype, model_class: Type, child_model_class: Type = None):
        """
        Register generated models in the global registry.

        Args:
            meta_doctype: MetaDoctype instance
            model_class: Generated model class
            child_model_class: Generated child table model (optional)
        """
        doctype_name = meta_doctype.name

        # Register main model
        DoctypeRegistry.register_model(doctype_name, model_class)

        # Register child model if exists
        if child_model_class:
            child_name = f"{doctype_name}_row"
            DoctypeRegistry.register_model(child_name, child_model_class)

        logger.info(f"Registered models for DocType: {doctype_name}")

    @staticmethod
    def create_table_in_database(model_class: Type, child_model_class: Type = None):
        """
        Create database tables for generated models using Django schema editor.

        Args:
            model_class: Generated model class
            child_model_class: Generated child model (optional)
        """
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        from django.db.migrations.state import ProjectState
        from django.apps import apps

        logger.info(f"Creating tables for model: {model_class.__name__}")

        # Register the model in Django's app registry temporarily
        try:
            # Create table using schema editor
            with connection.schema_editor() as schema_editor:
                # Check if main table exists
                table_name = model_class._meta.db_table
                if table_name not in connection.introspection.table_names():
                    logger.info(f"Creating table: {table_name}")
                    schema_editor.create_model(model_class)
                    logger.info(f"✓ Table created: {table_name}")
                else:
                    logger.info(f"Table already exists: {table_name}")
                
                # Create child table if exists
                if child_model_class:
                    child_table_name = child_model_class._meta.db_table
                    if child_table_name not in connection.introspection.table_names():
                        logger.info(f"Creating table: {child_table_name}")
                        schema_editor.create_model(child_model_class)
                        logger.info(f"✓ Table created: {child_table_name}")
                    else:
                        logger.info(f"Table already exists: {child_table_name}")
        except Exception as e:
            logger.error(f"Error creating tables: {str(e)}")
            # Don't fail completely, just log warning
            logger.warning(f"Tables may not have been created. Run 'python manage.py migrate' if needed.")

    @staticmethod
    def generate_complete(meta_doctype):
        """
        Complete generation pipeline for a DocType.

        Args:
            meta_doctype: MetaDoctype instance

        Returns:
            tuple: (model_class, child_model_class)
        """
        # Build model
        model_class = DoctypeBuilder.build_model(meta_doctype)

        # Build child table if needed
        child_model_class = None
        if meta_doctype.has_child_table:
            child_model_class = DoctypeBuilder.build_child_table_model(
                meta_doctype,
                model_class,
            )

        # Register in global registry
        DoctypeBuilder.register_models(meta_doctype, model_class, child_model_class)

        # Create tables in database
        DoctypeBuilder.create_table_in_database(model_class, child_model_class)

        # Generate Python code files
        CodeGenerator.generate_all_code(meta_doctype)

        # Save metadata as JSON (Frappe-style)
        JSONMetadataStorage.save_all_metadata(meta_doctype)

        # Mark as generated
        meta_doctype.is_generated = True
        meta_doctype.save(update_fields=['is_generated', 'last_generated'])

        logger.info(f"Complete generation finished for: {meta_doctype.name}")

        return model_class, child_model_class
