"""
Migration script to move existing DocTypes to new app-based structure.
Run this to reorganize existing files to the new folder structure.
"""
import logging
import shutil
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from core_doctype.meta.models import MetaDoctype
from core_doctype.builder.codegen import CodeGenerator
from core_doctype.builder.metadata import JSONMetadataStorage

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Migrate existing DocTypes to new app-based directory structure'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be migrated without making changes'
        )
        parser.add_argument(
            '--app',
            type=str,
            help='Migrate only DocTypes for specific app'
        )

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        filter_app = options.get('app')
        
        self.stdout.write(self.style.SUCCESS('\n📦 DocType Migration Tool\n'))
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No files will be changed\n'))
        
        # Get all generated DocTypes
        doctypes = MetaDoctype.objects.filter(is_generated=True)
        
        if filter_app:
            doctypes = doctypes.filter(app=filter_app)
        
        if not doctypes.exists():
            self.stdout.write(self.style.WARNING('No DocTypes found to migrate'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'Found {doctypes.count()} DocType(s) to migrate\n'))
        
        # Group by app
        apps = {}
        for doctype in doctypes:
            app = doctype.app or 'default'
            if app not in apps:
                apps[app] = []
            apps[app].append(doctype)
        
        # Migrate each app
        total_files = 0
        for app_name, app_doctypes in apps.items():
            self.stdout.write(self.style.SUCCESS(f'\n📍 App: {app_name}'))
            self.stdout.write('-' * 50)
            
            for doctype in app_doctypes:
                if self._migrate_doctype(doctype, dry_run):
                    total_files += 3  # model + serializer + viewset
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✓ {doctype.name}')
                    )
        
        self.stdout.write(self.style.SUCCESS(f'\n✓ Migration Complete!\n'))
        
        if not dry_run:
            self.stdout.write(
                f'Total files moved/created: {total_files}\n'
            )
        
        self.stdout.write(
            self.style.WARNING(
                'Note: Old files in dynamic_doctypes/ and doctypes_metadata/ '
                'can be manually deleted\n'
            )
        )

    def _migrate_doctype(self, doctype, dry_run=False):
        """Migrate a single DocType."""
        try:
            # Regenerate code with new structure
            if not dry_run:
                CodeGenerator.generate_all_code(doctype)
                JSONMetadataStorage.save_all_metadata(doctype)
            return True
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ {doctype.name}: {str(e)}')
            )
            return False
