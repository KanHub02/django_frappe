"""
JSON metadata storage for DocTypes (Frappe-style).
Stores DocType definitions as JSON files for version control and documentation.
"""
import json
import logging
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)


class JSONMetadataStorage:
    """Store DocType metadata as JSON files (Frappe-style)."""

    @staticmethod
    def get_metadata_path(app_name: str = None) -> Path:
        """Get or create the app-specific doctypes metadata directory.
        Structure: {app}/dynamic_doctype/metadata
        
        Args:
            app_name: Optional Django app name (defaults to 'default')
        """
        if not app_name:
            app_name = 'default'
        
        metadata_path = Path(settings.BASE_DIR) / app_name / 'dynamic_doctype' / 'metadata'
        metadata_path.mkdir(parents=True, exist_ok=True)
        return metadata_path

    @staticmethod
    def save_doctype_metadata(meta_doctype):
        """
        Save DocType metadata as JSON file.
        Structure: {app}/dynamic_doctype/metadata/{DocType}.json
        
        Args:
            meta_doctype: MetaDoctype instance
        """
        app_name = meta_doctype.app or 'default'
        metadata_path = JSONMetadataStorage.get_metadata_path(app_name)
        doctype_dir = metadata_path / meta_doctype.name
        doctype_dir.mkdir(exist_ok=True)
        
        # Get all fields
        fields = meta_doctype.get_fields()
        
        # Build field definitions
        field_definitions = []
        for field in fields:
            field_def = {
                'fieldname': field.fieldname,
                'fieldtype': field.fieldtype,
                'label': field.label,
                'required': field.required,
                'read_only': field.read_only,
                'hidden': field.hidden,
                'position': field.position,
                'options': field.options or '',
            }
            field_definitions.append(field_def)
        
        # Build metadata structure (Frappe-like)
        metadata = {
            'doctype': meta_doctype.name,
            'name': meta_doctype.name,
            'label': meta_doctype.label,
            'description': meta_doctype.description or '',
            'owner': str(meta_doctype.created_by) if meta_doctype.created_by else 'admin',
            'created': meta_doctype.created_at.isoformat() if meta_doctype.created_at else None,
            'modified': meta_doctype.updated_at.isoformat() if meta_doctype.updated_at else None,
            'is_submittable': True,
            'has_workflow': meta_doctype.has_workflow,
            'has_permissions': meta_doctype.has_permissions,
            'has_child_table': meta_doctype.has_child_table,
            'is_generated': meta_doctype.is_generated,
            'last_generated': meta_doctype.last_generated.isoformat() if meta_doctype.last_generated else None,
            'fields': field_definitions,
            'permissions': JSONMetadataStorage._build_permissions(meta_doctype),
        }
        
        # Save as JSON
        json_file = doctype_dir / f'{meta_doctype.name}.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✓ Saved metadata JSON: {json_file}")
        return json_file

    @staticmethod
    def _build_permissions(meta_doctype):
        """Build permissions structure."""
        permissions = []
        
        # Default permissions structure
        roles = ['System Manager', 'Editor', 'User', 'Guest']
        operations = ['read', 'write', 'submit', 'cancel']
        
        for role in roles:
            role_perms = {
                'role': role,
                'read': 1 if role != 'Guest' else 0,
                'write': 1 if role in ['System Manager', 'Editor'] else 0,
                'submit': 1 if role in ['System Manager', 'Editor'] else 0,
                'cancel': 1 if role == 'System Manager' else 0,
            }
            permissions.append(role_perms)
        
        return permissions

    @staticmethod
    def save_metadata_schema(meta_doctype):
        """
        Save detailed schema information for database/API documentation.
        Structure: {app}/dynamic_doctype/metadata/{DocType}/{DocType}_schema.json
        
        Args:
            meta_doctype: MetaDoctype instance
        """
        app_name = meta_doctype.app or 'default'
        metadata_path = JSONMetadataStorage.get_metadata_path(app_name)
        doctype_dir = metadata_path / meta_doctype.name
        doctype_dir.mkdir(exist_ok=True)
        
        fields = meta_doctype.get_fields()
        
        # Build schema with database info
        schema = {
            'doctype': meta_doctype.name,
            'database': {
                'table_name': f'core_doctype_dynamic_{meta_doctype.name}',
                'app_label': 'meta',
            },
            'fields': [],
            'api': {
                'list_endpoint': f'/api/doctypes/{meta_doctype.name}/',
                'detail_endpoint': f'/api/doctypes/{meta_doctype.name}/{{id}}/',
                'actions': [
                    {
                        'name': 'submit',
                        'method': 'POST',
                        'endpoint': f'/api/doctypes/{meta_doctype.name}/{{id}}/submit/',
                        'description': 'Submit the document'
                    },
                    {
                        'name': 'cancel',
                        'method': 'POST',
                        'endpoint': f'/api/doctypes/{meta_doctype.name}/{{id}}/cancel/',
                        'description': 'Cancel the document'
                    },
                    {
                        'name': 'amend',
                        'method': 'POST',
                        'endpoint': f'/api/doctypes/{meta_doctype.name}/{{id}}/amend/',
                        'description': 'Amend the document'
                    },
                ]
            }
        }
        
        # Add field schemas
        for field in fields:
            field_schema = {
                'name': field.fieldname,
                'label': field.label,
                'type': field.fieldtype,
                'required': field.required,
                'read_only': field.read_only,
                'hidden': field.hidden,
            }
            
            # Add type-specific info
            if field.fieldtype == 'Text':
                field_schema['max_length'] = 255
                field_schema['database_type'] = 'VARCHAR(255)'
            elif field.fieldtype == 'LongText':
                field_schema['database_type'] = 'TEXT'
            elif field.fieldtype == 'Int':
                field_schema['database_type'] = 'INTEGER'
            elif field.fieldtype == 'Float':
                field_schema['database_type'] = 'FLOAT'
            elif field.fieldtype == 'Decimal':
                field_schema['database_type'] = 'DECIMAL(12,2)'
                field_schema['precision'] = 12
                field_schema['scale'] = 2
            elif field.fieldtype == 'Boolean':
                field_schema['database_type'] = 'BOOLEAN'
            elif field.fieldtype == 'Date':
                field_schema['database_type'] = 'DATE'
            elif field.fieldtype == 'DateTime':
                field_schema['database_type'] = 'DATETIME'
            elif field.fieldtype == 'Email':
                field_schema['database_type'] = 'VARCHAR(255)'
            elif field.fieldtype == 'URL':
                field_schema['database_type'] = 'VARCHAR(500)'
            elif field.fieldtype == 'JSON':
                field_schema['database_type'] = 'JSON'
            
            schema['fields'].append(field_schema)
        
        # Save schema
        schema_file = doctype_dir / f'{meta_doctype.name}_schema.json'
        with open(schema_file, 'w', encoding='utf-8') as f:
            json.dump(schema, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✓ Saved schema JSON: {schema_file}")
        return schema_file

    @staticmethod
    def save_example_data(meta_doctype):
        """
        Save example/sample data for the DocType.
        Structure: {app}/dynamic_doctype/metadata/{DocType}/{DocType}_example.json
        
        Args:
            meta_doctype: MetaDoctype instance
        """
        app_name = meta_doctype.app or 'default'
        metadata_path = JSONMetadataStorage.get_metadata_path(app_name)
        doctype_dir = metadata_path / meta_doctype.name
        doctype_dir.mkdir(exist_ok=True)
        
        fields = meta_doctype.get_fields()
        
        # Build example data
        example = {
            'doctype': meta_doctype.name,
            'name': f'{meta_doctype.name.upper()}-001',
            'status': 'Draft',
        }
        
        # Add example values for each field
        for field in fields:
            if field.fieldtype == 'ChildTable':
                example[field.fieldname] = []
            elif field.fieldtype == 'Text':
                example[field.fieldname] = f'Sample {field.label}'
            elif field.fieldtype == 'LongText':
                example[field.fieldname] = f'This is a sample {field.label} text.'
            elif field.fieldtype == 'Int':
                example[field.fieldname] = 100
            elif field.fieldtype == 'Float':
                example[field.fieldname] = 99.99
            elif field.fieldtype == 'Decimal':
                example[field.fieldname] = '99.99'
            elif field.fieldtype == 'Boolean':
                example[field.fieldname] = True
            elif field.fieldtype == 'Date':
                example[field.fieldname] = '2025-12-05'
            elif field.fieldtype == 'DateTime':
                example[field.fieldname] = '2025-12-05T10:30:00Z'
            elif field.fieldtype == 'Time':
                example[field.fieldname] = '10:30:00'
            elif field.fieldtype == 'Email':
                example[field.fieldname] = f'{field.fieldname}@example.com'
            elif field.fieldtype == 'URL':
                example[field.fieldname] = 'https://example.com'
            elif field.fieldtype == 'Select':
                example[field.fieldname] = 'Option 1'
            elif field.fieldtype == 'JSON':
                example[field.fieldname] = {}
        
        # Save example data
        example_file = doctype_dir / f'{meta_doctype.name}_example.json'
        with open(example_file, 'w', encoding='utf-8') as f:
            json.dump(example, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✓ Saved example data: {example_file}")
        return example_file

    @staticmethod
    def save_all_metadata(meta_doctype):
        """
        Save all metadata files for a DocType.
        
        Args:
            meta_doctype: MetaDoctype instance
        """
        logger.info(f"Saving metadata for: {meta_doctype.name}")
        
        try:
            # Save main metadata (Frappe-like doctype.json)
            JSONMetadataStorage.save_doctype_metadata(meta_doctype)
            
            # Save detailed schema
            JSONMetadataStorage.save_metadata_schema(meta_doctype)
            
            # Save example data
            JSONMetadataStorage.save_example_data(meta_doctype)
            
            logger.info(f"✓ All metadata saved for: {meta_doctype.name}")
            return True
        except Exception as e:
            logger.error(f"✗ Error saving metadata: {str(e)}")
            return False

    @staticmethod
    def list_all_metadata(app_name: str = None) -> dict:
        """
        List all saved DocTypes metadata for a specific app.
        
        Args:
            app_name: Optional Django app name (defaults to 'default')
        
        Returns:
            dict: Mapping of doctype names to their metadata
        """
        if not app_name:
            app_name = 'default'
        
        metadata_path = JSONMetadataStorage.get_metadata_path(app_name)
        doctypes = {}
        
        for doctype_dir in metadata_path.iterdir():
            if doctype_dir.is_dir():
                json_file = doctype_dir / f'{doctype_dir.name}.json'
                if json_file.exists():
                    with open(json_file, 'r', encoding='utf-8') as f:
                        doctypes[doctype_dir.name] = json.load(f)
        
        return doctypes
