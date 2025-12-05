"""
Tests for DocType Builder and Meta models.
"""
from django.test import TestCase
from django.contrib.auth.models import User
from core_doctype.meta.models import MetaDoctype, MetaField
from core_doctype.builder.builder import DoctypeBuilder
from core_doctype.builder.registry import DoctypeRegistry
from core_doctype.builder.api import DynamicSerializerFactory, DynamicViewSetFactory


class MetaDoctypeModelTest(TestCase):
    """Test MetaDoctype model."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')

    def test_create_meta_doctype(self):
        """Test creating a MetaDoctype."""
        meta = MetaDoctype.objects.create(
            name='custom_order',
            label='Custom Order',
            doctype='List',
            description='Custom order DocType',
            created_by=self.user,
        )

        self.assertEqual(meta.name, 'custom_order')
        self.assertEqual(meta.label, 'Custom Order')
        self.assertFalse(meta.is_generated)

    def test_meta_doctype_string_representation(self):
        """Test string representation."""
        meta = MetaDoctype.objects.create(
            name='test_doc',
            label='Test Document',
            created_by=self.user,
        )

        self.assertEqual(str(meta), 'Test Document (test_doc)')

    def test_get_fields(self):
        """Test getting fields from MetaDoctype."""
        meta = MetaDoctype.objects.create(
            name='test_doc',
            label='Test Document',
            created_by=self.user,
        )

        # Create fields
        MetaField.objects.create(
            doctype=meta,
            fieldname='name',
            label='Name',
            fieldtype='Text',
            position=1,
        )
        MetaField.objects.create(
            doctype=meta,
            fieldname='amount',
            label='Amount',
            fieldtype='Float',
            position=2,
        )

        fields = meta.get_fields()
        self.assertEqual(fields.count(), 2)
        self.assertEqual(fields[0].fieldname, 'name')


class MetaFieldModelTest(TestCase):
    """Test MetaField model."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.meta = MetaDoctype.objects.create(
            name='test_doc',
            label='Test Document',
            created_by=self.user,
        )

    def test_create_meta_field(self):
        """Test creating a MetaField."""
        field = MetaField.objects.create(
            doctype=self.meta,
            fieldname='title',
            label='Title',
            fieldtype='Text',
            required=True,
        )

        self.assertEqual(field.fieldname, 'title')
        self.assertTrue(field.required)

    def test_field_string_representation(self):
        """Test field string representation."""
        field = MetaField.objects.create(
            doctype=self.meta,
            fieldname='title',
            label='Title',
            fieldtype='Text',
        )

        self.assertEqual(str(field), 'test_doc.title')

    def test_get_django_field(self):
        """Test getting Django field from MetaField."""
        # Text field
        field = MetaField(fieldtype='Text')
        django_field_info = field.get_django_field()
        self.assertEqual(django_field_info[0], 'CharField')

        # Integer field
        field = MetaField(fieldtype='Int')
        django_field_info = field.get_django_field()
        self.assertEqual(django_field_info[0], 'IntegerField')

        # Float field
        field = MetaField(fieldtype='Float')
        django_field_info = field.get_django_field()
        self.assertEqual(django_field_info[0], 'DecimalField')


class DoctypeBuilderTest(TestCase):
    """Test DoctypeBuilder."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')

    def test_build_model(self):
        """Test building a model from MetaDoctype."""
        # Create MetaDoctype with fields
        meta = MetaDoctype.objects.create(
            name='invoice',
            label='Invoice',
            created_by=self.user,
        )

        MetaField.objects.create(
            doctype=meta,
            fieldname='invoice_no',
            label='Invoice Number',
            fieldtype='Text',
            required=True,
            position=1,
        )

        MetaField.objects.create(
            doctype=meta,
            fieldname='amount',
            label='Amount',
            fieldtype='Float',
            position=2,
        )

        # Build model
        model_class = DoctypeBuilder.build_model(meta)

        # Check model
        self.assertEqual(model_class.__name__, 'invoice')
        self.assertTrue(hasattr(model_class, 'invoice_no'))
        self.assertTrue(hasattr(model_class, 'amount'))

    def test_build_model_with_all_field_types(self):
        """Test building model with all field types."""
        meta = MetaDoctype.objects.create(
            name='complete_doc',
            label='Complete Document',
            created_by=self.user,
        )

        field_types = [
            ('text_field', 'Text'),
            ('long_field', 'LongText'),
            ('int_field', 'Int'),
            ('float_field', 'Float'),
            ('date_field', 'Date'),
            ('datetime_field', 'Datetime'),
            ('bool_field', 'Boolean'),
            ('json_field', 'JSON'),
        ]

        for i, (fieldname, fieldtype) in enumerate(field_types):
            MetaField.objects.create(
                doctype=meta,
                fieldname=fieldname,
                label=fieldname.title(),
                fieldtype=fieldtype,
                position=i + 1,
            )

        # Build model
        model_class = DoctypeBuilder.build_model(meta)

        # Check all fields exist
        for fieldname, _ in field_types:
            self.assertTrue(hasattr(model_class, fieldname))

    def test_build_child_table_model(self):
        """Test building child table model."""
        meta = MetaDoctype.objects.create(
            name='order',
            label='Order',
            has_child_table=True,
            created_by=self.user,
        )

        # Build parent model
        model_class = DoctypeBuilder.build_model(meta)

        # Build child table
        child_model = DoctypeBuilder.build_child_table_model(meta, model_class)

        self.assertEqual(child_model.__name__, 'orderRow')


class DoctypeRegistryTest(TestCase):
    """Test DoctypeRegistry."""

    def test_register_and_get_model(self):
        """Test registering and retrieving models."""
        from django.db import models

        # Create a dummy model
        class DummyModel(models.Model):
            class Meta:
                app_label = 'test'

        # Register
        DoctypeRegistry.register_model('dummy', DummyModel)

        # Check registration
        self.assertTrue(DoctypeRegistry.has_model('dummy'))
        self.assertEqual(DoctypeRegistry.get_model('dummy'), DummyModel)

    def test_get_all_models(self):
        """Test getting all registered models."""
        from django.db import models

        class Model1(models.Model):
            class Meta:
                app_label = 'test'

        class Model2(models.Model):
            class Meta:
                app_label = 'test'

        DoctypeRegistry.register_model('model1', Model1)
        DoctypeRegistry.register_model('model2', Model2)

        all_models = DoctypeRegistry.get_all_models()
        self.assertIn('model1', all_models)
        self.assertIn('model2', all_models)

    def test_unregister_model(self):
        """Test unregistering models."""
        from django.db import models

        class DummyModel(models.Model):
            class Meta:
                app_label = 'test'

        DoctypeRegistry.register_model('dummy', DummyModel)
        self.assertTrue(DoctypeRegistry.has_model('dummy'))

        DoctypeRegistry.unregister_model('dummy')
        self.assertFalse(DoctypeRegistry.has_model('dummy'))


class DynamicSerializerFactoryTest(TestCase):
    """Test DynamicSerializerFactory."""

    def test_create_serializer(self):
        """Test creating a serializer."""
        from core_doctype.testdoctype.models import TestDocument

        serializer_class = DynamicSerializerFactory.create_serializer(TestDocument)

        # Check serializer
        self.assertTrue(hasattr(serializer_class, 'Meta'))
        self.assertEqual(serializer_class.Meta.model, TestDocument)


class DynamicViewSetFactoryTest(TestCase):
    """Test DynamicViewSetFactory."""

    def test_create_viewset(self):
        """Test creating a ViewSet."""
        from core_doctype.testdoctype.models import TestDocument

        viewset_class = DynamicViewSetFactory.create_viewset(TestDocument)

        # Check ViewSet
        self.assertTrue(hasattr(viewset_class, 'get_queryset'))
        self.assertTrue(hasattr(viewset_class, 'submit'))
        self.assertTrue(hasattr(viewset_class, 'cancel'))


class DoctypeBuilderIntegrationTest(TestCase):
    """Integration tests for full builder workflow."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(username='testuser', password='testpass')

    def test_complete_generation_workflow(self):
        """Test complete DocType generation workflow."""
        # Create MetaDoctype
        meta = MetaDoctype.objects.create(
            name='product',
            label='Product',
            has_child_table=True,
            created_by=self.user,
        )

        # Add fields
        MetaField.objects.create(
            doctype=meta,
            fieldname='product_name',
            label='Product Name',
            fieldtype='Text',
            required=True,
            position=1,
        )

        MetaField.objects.create(
            doctype=meta,
            fieldname='price',
            label='Price',
            fieldtype='Float',
            position=2,
        )

        # Generate
        model_class, child_model_class = DoctypeBuilder.generate_complete(meta)

        # Verify
        self.assertTrue(meta.is_generated)
        self.assertIsNotNone(DoctypeRegistry.get_model('product'))

    def test_meta_to_model_to_api_pipeline(self):
        """Test full pipeline from meta to working API."""
        # Create MetaDoctype
        meta = MetaDoctype.objects.create(
            name='invoice',
            label='Invoice',
            created_by=self.user,
        )

        # Add fields
        MetaField.objects.create(
            doctype=meta,
            fieldname='invoice_number',
            label='Invoice Number',
            fieldtype='Text',
            required=True,
            position=1,
        )

        # Generate model
        model_class = DoctypeBuilder.build_model(meta)

        # Create serializer
        serializer_class = DynamicSerializerFactory.create_serializer(model_class)

        # Create ViewSet
        viewset_class = DynamicViewSetFactory.create_viewset(
            model_class,
            serializer_class,
            'invoice',
        )

        # Verify everything is connected
        self.assertEqual(viewset_class.serializer_class, serializer_class)
        self.assertTrue(hasattr(viewset_class, 'submit'))
        self.assertTrue(hasattr(viewset_class, 'cancel'))
