"""
Tests for TestDocument and DocType framework.
"""
from django.test import TestCase
from django.contrib.auth.models import User, Group
from core_doctype.testdoctype.models import TestDocument, TestDocumentRow
from core_doctype.testdoctype.logic.permissions import TestDocumentPermissions
from core_doctype.testdoctype.logic.workflow import TestDocumentWorkflow
from core_doctype.utils.exceptions import ValidationError, InvalidTransition, PermissionError


class TestDocumentModelTest(TestCase):
    """Test TestDocument model and lifecycle hooks."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.admin_user = User.objects.create_user(username='admin', password='adminpass')
        self.admin_user.is_superuser = True
        self.admin_user.save()

    def test_document_creation(self):
        """Test document creation with auto-naming."""
        doc = TestDocument.objects.create(
            title='Test Document',
            amount=100,
            created_by=self.user,
        )

        self.assertIsNotNone(doc.name)
        self.assertTrue(doc.name.startswith('TestDocument-'))
        self.assertEqual(doc.status, 'Draft')
        self.assertEqual(doc.doctype, 'TestDocument')

    def test_document_autoname(self):
        """Test autoname generation."""
        doc = TestDocument.objects.create(
            title='Test Doc',
            created_by=self.user,
        )
        self.assertIsNotNone(doc.name)
        self.assertTrue(doc.name.startswith('TestDocument-'))

    def test_document_validation_required_fields(self):
        """Test validation of required fields."""
        doc = TestDocument(
            title='',
            created_by=self.user,
        )

        with self.assertRaises(ValidationError):
            doc.save()

    def test_document_validation_negative_amount(self):
        """Test validation of amount field."""
        doc = TestDocument(
            title='Test',
            amount=-100,
            created_by=self.user,
        )

        with self.assertRaises(ValidationError):
            doc.save()

    def test_document_before_save_hook(self):
        """Test before_save hook sets owner."""
        doc = TestDocument.objects.create(
            title='Test',
            created_by=self.user,
        )

        self.assertEqual(doc.owner, self.user.username)

    def test_document_lifecycle_hooks(self):
        """Test that lifecycle hooks are called in correct order."""
        doc = TestDocument.objects.create(
            title='Test',
            created_by=self.user,
        )

        # Hooks should have been called during creation
        self.assertEqual(doc.status, 'Draft')
        self.assertEqual(doc.owner, self.user.username)


class TestDocumentChildTableTest(TestCase):
    """Test child table (rows) functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.doc = TestDocument.objects.create(
            title='Document with Rows',
            created_by=self.user,
        )

    def test_create_row(self):
        """Test creating a child table row."""
        row = TestDocumentRow.objects.create(
            parent=self.doc,
            item_name='Item 1',
            quantity=5,
            value=10.50,
        )

        self.assertEqual(row.parent, self.doc)
        self.assertEqual(row.item_name, 'Item 1')
        self.assertEqual(row.quantity, 5)
        self.assertEqual(row.value, 10.50)

    def test_row_line_total(self):
        """Test row line total calculation."""
        row = TestDocumentRow.objects.create(
            parent=self.doc,
            item_name='Item 1',
            quantity=5,
            value=10.00,
        )

        self.assertEqual(row.line_total, 50.00)

    def test_document_total_value(self):
        """Test document total value from all rows."""
        TestDocumentRow.objects.create(
            parent=self.doc,
            item_name='Item 1',
            quantity=2,
            value=10.00,
        )
        TestDocumentRow.objects.create(
            parent=self.doc,
            item_name='Item 2',
            quantity=3,
            value=5.00,
        )

        total = self.doc.total_value
        self.assertEqual(total, 35.00)

    def test_row_cascade_delete(self):
        """Test rows are deleted when document is deleted."""
        row = TestDocumentRow.objects.create(
            parent=self.doc,
            item_name='Item 1',
            quantity=1,
            value=10.00,
        )

        self.doc.delete()

        with self.assertRaises(TestDocumentRow.DoesNotExist):
            TestDocumentRow.objects.get(id=row.id)


class TestDocumentWorkflowTest(TestCase):
    """Test workflow transitions."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.doc = TestDocument.objects.create(
            title='Test',
            created_by=self.user,
        )
        TestDocumentRow.objects.create(
            parent=self.doc,
            item_name='Item 1',
            quantity=1,
            value=10.00,
        )
        self.workflow = TestDocumentWorkflow()

    def test_submit_from_draft(self):
        """Test submitting document from Draft status."""
        self.assertEqual(self.doc.status, 'Draft')

        self.workflow.apply(self.doc, 'Submitted', user=self.user)

        self.doc.refresh_from_db()
        self.assertEqual(self.doc.status, 'Submitted')
        self.assertEqual(self.doc.submitted_by, self.user)

    def test_cancel_from_submitted(self):
        """Test cancelling document from Submitted status."""
        self.doc.status = 'Submitted'
        self.doc.submitted_by = self.user
        self.doc.save()

        self.workflow.apply(self.doc, 'Cancelled', user=self.user)

        self.doc.refresh_from_db()
        self.assertEqual(self.doc.status, 'Cancelled')

    def test_invalid_transition(self):
        """Test that invalid transitions raise error."""
        self.doc.status = 'Submitted'
        self.doc.save()

        with self.assertRaises(InvalidTransition):
            self.workflow.apply(self.doc, 'Draft', user=self.user)

    def test_cannot_submit_without_rows(self):
        """Test that document without rows cannot be submitted."""
        new_doc = TestDocument.objects.create(
            title='Empty Doc',
            created_by=self.user,
        )

        can_submit = self.workflow.can_submit(new_doc)
        self.assertFalse(can_submit)

    def test_get_allowed_transitions(self):
        """Test getting allowed transitions for a state."""
        transitions = self.workflow.get_allowed_transitions('Draft')
        self.assertIn('Submitted', transitions)

        transitions = self.workflow.get_allowed_transitions('Submitted')
        self.assertIn('Cancelled', transitions)


class TestDocumentPermissionsTest(TestCase):
    """Test permission system."""

    def setUp(self):
        """Set up test fixtures."""
        self.creator = User.objects.create_user(username='creator', password='pass')
        self.editor_user = User.objects.create_user(username='editor', password='pass')
        self.viewer_user = User.objects.create_user(username='viewer', password='pass')
        self.guest_user = User.objects.create_user(username='guest', password='pass')
        self.admin_user = User.objects.create_user(username='admin', password='pass')
        self.admin_user.is_superuser = True
        self.admin_user.save()

        # Create groups
        editor_group = Group.objects.create(name='editor')
        viewer_group = Group.objects.create(name='viewer')
        admin_group = Group.objects.create(name='admin')

        self.editor_user.groups.add(editor_group)
        self.viewer_user.groups.add(viewer_group)
        self.admin_user.groups.add(admin_group)

        self.doc = TestDocument.objects.create(
            title='Test',
            created_by=self.creator,
        )
        self.perm_manager = TestDocumentPermissions()

    def test_user_role_detection(self):
        """Test user role detection from groups."""
        self.assertEqual(self.perm_manager.get_user_role(self.creator), 'guest')
        self.assertEqual(self.perm_manager.get_user_role(self.admin_user), 'admin')
        self.assertEqual(self.perm_manager.get_user_role(self.editor_user), 'editor')
        self.assertEqual(self.perm_manager.get_user_role(self.viewer_user), 'viewer')

    def test_read_permission(self):
        """Test read permission."""
        # Admin can read
        self.assertTrue(self.perm_manager.can_read(self.admin_user, self.doc))

        # Editor can read
        self.assertTrue(self.perm_manager.can_read(self.editor_user, self.doc))

        # Viewer can read
        self.assertTrue(self.perm_manager.can_read(self.viewer_user, self.doc))

        # Guest cannot read
        self.assertFalse(self.perm_manager.can_read(self.guest_user, self.doc))

    def test_write_permission_draft_only(self):
        """Test write permission only for Draft documents."""
        # Creator needs editor role to write
        editor_group = Group.objects.get(name='editor')
        self.creator.groups.add(editor_group)
        
        # Now creator can write Draft
        self.assertTrue(self.perm_manager.can_write(self.creator, self.doc))

        # Submitted document cannot be edited
        self.doc.status = 'Submitted'
        self.doc.save()
        self.assertFalse(self.perm_manager.can_write(self.creator, self.doc))

    def test_write_permission_creator_only(self):
        """Test write permission restricted to creator in Draft."""
        self.doc.status = 'Draft'
        self.doc.save()

        # Creator needs editor role to write
        editor_group = Group.objects.get(name='editor')
        self.creator.groups.add(editor_group)
        
        # Now creator can write
        self.assertTrue(self.perm_manager.can_write(self.creator, self.doc))

        # Admin can write
        self.assertTrue(self.perm_manager.can_write(self.admin_user, self.doc))

        # Other editor cannot write document created by different user
        other_editor = User.objects.create_user(username='other_editor', password='pass')
        other_editor.groups.add(editor_group)
        self.assertFalse(self.perm_manager.can_write(other_editor, self.doc))

    def test_submit_permission(self):
        """Test submit permission."""
        # Creator (guest) cannot submit
        self.assertFalse(self.perm_manager.can_submit(self.creator, self.doc))

        # Editor can submit
        self.assertTrue(self.perm_manager.can_submit(self.editor_user, self.doc))

        # Admin can submit
        self.assertTrue(self.perm_manager.can_submit(self.admin_user, self.doc))

    def test_cancel_permission(self):
        """Test cancel permission."""
        self.doc.status = 'Submitted'
        self.doc.submitted_by = self.editor_user
        self.doc.save()

        # Submitter can cancel
        self.assertTrue(self.perm_manager.can_cancel(self.editor_user, self.doc))

        # Admin can cancel
        self.assertTrue(self.perm_manager.can_cancel(self.admin_user, self.doc))

        # Others cannot cancel
        self.assertFalse(self.perm_manager.can_cancel(self.creator, self.doc))

    def test_assert_permissions(self):
        """Test assertion methods raise errors."""
        # Can read
        self.perm_manager.assert_can_read(self.admin_user, self.doc)

        # Cannot read - should raise
        with self.assertRaises(PermissionError):
            self.perm_manager.assert_can_read(self.guest_user, self.doc)


class TestDocumentStateTransitionsTest(TestCase):
    """Test document state transitions and amend."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.doc = TestDocument.objects.create(
            title='Test',
            amount=100,
            created_by=self.user,
        )

    def test_submit_document(self):
        """Test submit operation."""
        # Create at least one row (required for submit)
        TestDocumentRow.objects.create(
            parent=self.doc,
            item_name='Item 1',
            quantity=1,
            value=10.00,
        )
        
        self.doc.submit(user=self.user)

        self.doc.refresh_from_db()
        self.assertEqual(self.doc.status, 'Submitted')
        self.assertEqual(self.doc.submitted_by, self.user)
        self.assertIsNotNone(self.doc.submitted_at)

    def test_cancel_document(self):
        """Test cancel operation."""
        self.doc.status = 'Submitted'
        self.doc.submitted_by = self.user
        self.doc.save()

        self.doc.cancel(user=self.user)

        self.doc.refresh_from_db()
        self.assertEqual(self.doc.status, 'Cancelled')

    def test_amend_document(self):
        """Test amend operation creates new copy."""
        self.doc.status = 'Submitted'
        self.doc.submitted_by = self.user
        self.doc.save()

        # Store original pk
        original_pk = self.doc.pk
        original_title = self.doc.title
        original_amount = self.doc.amount

        self.doc.cancel()
        amended_doc = self.doc.amend()

        # New document should be created with different pk
        self.assertNotEqual(amended_doc.pk, original_pk)
        self.assertEqual(amended_doc.status, 'Draft')
        self.assertEqual(amended_doc.title, original_title)
        self.assertEqual(amended_doc.amount, original_amount)

    def test_cannot_submit_cancelled(self):
        """Test that cancelled documents cannot be submitted."""
        self.doc.status = 'Cancelled'
        self.doc.save()

        with self.assertRaises(ValidationError):
            self.doc.submit(user=self.user)

    def test_cannot_cancel_draft(self):
        """Test that draft documents cannot be cancelled."""
        self.assertEqual(self.doc.status, 'Draft')

        with self.assertRaises(ValidationError):
            self.doc.cancel()
