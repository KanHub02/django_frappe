"""
Django management command to manage and view DocType metadata.
Usage:
  python manage.py doctype_metadata --list
  python manage.py doctype_metadata --show Lol
  python manage.py doctype_metadata --generate Lol
  python manage.py doctype_metadata --regenerate
"""
from django.core.management.base import BaseCommand, CommandError
from core_doctype.builder.metadata import JSONMetadataStorage
from core_doctype.meta.models import MetaDoctype
import json


class Command(BaseCommand):
    help = 'Manage DocType metadata and JSON definitions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--list',
            action='store_true',
            help='List all generated DocTypes'
        )
        parser.add_argument(
            '--show',
            type=str,
            help='Show metadata for a specific DocType'
        )
        parser.add_argument(
            '--generate',
            type=str,
            help='Generate metadata for a specific DocType'
        )
        parser.add_argument(
            '--regenerate',
            action='store_true',
            help='Regenerate metadata for all DocTypes'
        )
        parser.add_argument(
            '--format',
            type=str,
            choices=['json', 'pretty'],
            default='pretty',
            help='Output format'
        )
        parser.add_argument(
            '--app',
            type=str,
            default='default',
            help='Django app name (default: "default")'
        )

    def handle(self, *args, **options):
        if options['list']:
            self.list_doctypes(**options)
        elif options['show']:
            self.show_doctype(options['show'], **options)
        elif options['generate']:
            self.generate_metadata(options['generate'], **options)
        elif options['regenerate']:
            self.regenerate_all(**options)
        else:
            self.stdout.write(
                self.style.WARNING(
                    'No action specified. Use --list, --show, --generate, or --regenerate'
                )
            )

    def list_doctypes(self, **options):
        """List all DocTypes with metadata."""
        app_name = options.get('app', 'default')
        metadata = JSONMetadataStorage.list_all_metadata(app_name)
        
        if not metadata:
            self.stdout.write(self.style.WARNING(f'No DocTypes found in app: {app_name}'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'\n📋 Generated DocTypes (app: {app_name}):\n'))
        
        for doctype_name, meta in metadata.items():
            self.stdout.write(
                self.style.SUCCESS(f'  ✓ {doctype_name}')
                + self.style.WARNING(f" ({meta['label']})")
            )
            self.stdout.write(f"    Fields: {len(meta.get('fields', []))}")
            self.stdout.write(f"    Submittable: {meta.get('is_submittable', False)}")
            self.stdout.write(f"    Workflow: {meta.get('has_workflow', False)}")
            self.stdout.write('')

    def show_doctype(self, doctype, format='pretty', **options):
        """Show metadata for a specific DocType."""
        app_name = options.get('app', 'default')
        metadata = JSONMetadataStorage.list_all_metadata(app_name)
        
        if doctype not in metadata:
            raise CommandError(f'DocType not found: {doctype} in app: {app_name}')
        
        meta = metadata[doctype]
        
        if format == 'json':
            self.stdout.write(json.dumps(meta, indent=2, ensure_ascii=False))
        else:
            # Pretty format
            self.stdout.write(self.style.SUCCESS(f'DocType: {meta["doctype"]}\n'))
            self.stdout.write(f'Label: {meta["label"]}')
            self.stdout.write(f'Owner: {meta["owner"]}')
            self.stdout.write(f'Created: {meta["created"]}')
            self.stdout.write(f'Modified: {meta["modified"]}\n')
            
            self.stdout.write(self.style.SUCCESS('Fields:'))
            for field in meta.get('fields', []):
                required = '(Required)' if field['required'] else '(Optional)'
                self.stdout.write(
                    f"  • {field['fieldname']}: {field['fieldtype']} {required}"
                )
            
            self.stdout.write('')
            self.stdout.write(self.style.SUCCESS('Permissions:'))
            for perm in meta.get('permissions', []):
                self.stdout.write(f"  • {perm['role']}")
                self.stdout.write(
                    f"    Read: {perm['read']}, Write: {perm['write']}, "
                    f"Submit: {perm['submit']}, Cancel: {perm['cancel']}\n"
                )

    def generate_metadata(self, doctype, **options):
        """Generate metadata for a DocType."""
        try:
            meta_doctype = MetaDoctype.objects.get(name=doctype)
        except MetaDoctype.DoesNotExist:
            raise CommandError(f'DocType not found: {doctype}')
        
        success = JSONMetadataStorage.save_all_metadata(meta_doctype)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS(f'\n✓ Metadata generated for: {doctype}\n')
            )
        else:
            raise CommandError(f'Failed to generate metadata for: {doctype}')

    def regenerate_all(self, **options):
        """Regenerate metadata for all DocTypes."""
        doctypes = MetaDoctype.objects.filter(is_generated=True)
        
        if not doctypes.exists():
            self.stdout.write(self.style.WARNING('No generated DocTypes found'))
            return
        
        self.stdout.write('')
        count = 0
        for doctype in doctypes:
            try:
                JSONMetadataStorage.save_all_metadata(doctype)
                count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'✓ {doctype.name}')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ {doctype.name}: {str(e)}')
                )
        
        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(f'✓ Regenerated metadata for {count} DocTypes\n')
        )

