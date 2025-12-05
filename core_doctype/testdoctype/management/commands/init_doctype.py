"""
Initialize test data for DocType framework.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from core_doctype.testdoctype.models import TestDocument, TestDocumentRow


class Command(BaseCommand):
    help = 'Initialize test data for DocType framework'

    def add_arguments(self, parser):
        parser.add_argument(
            '--with-samples',
            action='store_true',
            help='Create sample test documents',
        )

    def handle(self, *args, **options):
        """Initialize data."""
        self.stdout.write(self.style.SUCCESS('Starting initialization...'))

        # Create groups
        self.create_groups()

        # Create test users
        self.create_users()

        # Create sample documents if requested
        if options['with_samples']:
            self.create_sample_documents()

        self.stdout.write(self.style.SUCCESS('✓ Initialization completed'))

    def create_groups(self):
        """Create user groups for permission system."""
        groups = ['admin', 'editor', 'viewer']
        for group_name in groups:
            group, created = Group.objects.get_or_create(name=group_name)
            status = 'created' if created else 'exists'
            self.stdout.write(f"  Group '{group_name}': {status}")

    def create_users(self):
        """Create test users."""
        users = [
            {
                'username': 'admin',
                'email': 'admin@example.com',
                'password': 'admin123',
                'is_staff': True,
                'is_superuser': True,
                'groups': ['admin'],
            },
            {
                'username': 'editor',
                'email': 'editor@example.com',
                'password': 'editor123',
                'groups': ['editor'],
            },
            {
                'username': 'viewer',
                'email': 'viewer@example.com',
                'password': 'viewer123',
                'groups': ['viewer'],
            },
        ]

        for user_data in users:
            username = user_data['username']
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': user_data['email'],
                    'is_staff': user_data.get('is_staff', False),
                    'is_superuser': user_data.get('is_superuser', False),
                },
            )

            if created:
                user.set_password(user_data['password'])
                user.save()
                self.stdout.write(f"  User '{username}': created")
            else:
                self.stdout.write(f"  User '{username}': exists")

            # Add to groups
            groups = user_data.get('groups', [])
            for group_name in groups:
                group = Group.objects.get(name=group_name)
                user.groups.add(group)

    def create_sample_documents(self):
        """Create sample test documents."""
        admin_user = User.objects.get(username='admin')
        editor_user = User.objects.get(username='editor')

        # Sample Document 1 - Draft
        doc1, created = TestDocument.objects.get_or_create(
            name='TestDocument-DRAFT001',
            defaults={
                'title': 'Sample Order (Draft)',
                'description': 'This is a draft order for testing',
                'amount': 1000.00,
                'owner': 'John Doe',
                'status': 'Draft',
                'created_by': admin_user,
            },
        )

        if created:
            # Add rows
            TestDocumentRow.objects.create(
                parent=doc1,
                item_name='Item 1',
                quantity=5,
                value=100.00,
                row_index=1,
            )
            TestDocumentRow.objects.create(
                parent=doc1,
                item_name='Item 2',
                quantity=10,
                value=50.00,
                row_index=2,
            )
            self.stdout.write("  Sample Document (Draft): created")
        else:
            self.stdout.write("  Sample Document (Draft): exists")

        # Sample Document 2 - Submitted
        doc2, created = TestDocument.objects.get_or_create(
            name='TestDocument-SUBMITTED001',
            defaults={
                'title': 'Sample Order (Submitted)',
                'description': 'This is a submitted order',
                'amount': 2000.00,
                'owner': 'Jane Smith',
                'status': 'Submitted',
                'created_by': editor_user,
                'submitted_by': editor_user,
            },
        )

        if created:
            TestDocumentRow.objects.create(
                parent=doc2,
                item_name='Service A',
                quantity=3,
                value=200.00,
                row_index=1,
            )
            TestDocumentRow.objects.create(
                parent=doc2,
                item_name='Service B',
                quantity=2,
                value=300.00,
                row_index=2,
            )
            self.stdout.write("  Sample Document (Submitted): created")
        else:
            self.stdout.write("  Sample Document (Submitted): exists")

        # Sample Document 3 - Cancelled
        doc3, created = TestDocument.objects.get_or_create(
            name='TestDocument-CANCELLED001',
            defaults={
                'title': 'Sample Order (Cancelled)',
                'description': 'This order was cancelled',
                'amount': 500.00,
                'owner': 'Bob Wilson',
                'status': 'Cancelled',
                'created_by': admin_user,
            },
        )

        if created:
            TestDocumentRow.objects.create(
                parent=doc3,
                item_name='Product X',
                quantity=1,
                value=500.00,
                row_index=1,
            )
            self.stdout.write("  Sample Document (Cancelled): created")
        else:
            self.stdout.write("  Sample Document (Cancelled): exists")
