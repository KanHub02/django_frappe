"""
Meta models for DocType definition and field structure.
"""
from django.db import models
from django.contrib.auth.models import User


class MetaDoctype(models.Model):
    """
    Meta definition for dynamically created DocTypes.
    Stores structure information for code generation.
    """

    DOCTYPE_CHOICES = [
        ('List', 'List Document'),
        ('Single', 'Single Record'),
        ('Tree', 'Tree Structure'),
        ('Report', 'Report'),
    ]

    # Identification
    name = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Unique identifier (snake_case recommended)",
    )
    label = models.CharField(
        max_length=255,
        help_text="Human-readable name",
    )
    app = models.CharField(
        max_length=255,
        default='default',
        db_index=True,
        help_text="Django app name (e.g., 'crm', 'hr', 'accounting')",
    )
    
    # Configuration
    doctype = models.CharField(
        max_length=50,
        choices=DOCTYPE_CHOICES,
        default='List',
        help_text="Type of DocType",
    )
    description = models.TextField(
        blank=True,
        help_text="Description of the DocType",
    )
    
    # Features
    has_child_table = models.BooleanField(
        default=False,
        help_text="Can have child table rows",
    )
    has_workflow = models.BooleanField(
        default=True,
        help_text="Enable Draft/Submitted/Cancelled workflow",
    )
    has_permissions = models.BooleanField(
        default=True,
        help_text="Enable permission control",
    )
    
    # Audit
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='meta_doctypes_created',
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Generation status
    is_generated = models.BooleanField(
        default=False,
        help_text="Whether model has been generated",
    )
    last_generated = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last successful generation timestamp",
    )
    
    class Meta:
        app_label = 'meta'
        db_table = 'core_doctype_meta_doctype'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.label} ({self.name})"

    def get_fields(self):
        """Get all fields for this doctype."""
        return self.fields.filter(deleted=False).order_by('position')

    def get_child_table_name(self):
        """Get child table name."""
        return f"{self.name}Row"


class MetaField(models.Model):
    """
    Meta definition for individual fields in a DocType.
    """

    FIELDTYPE_CHOICES = [
        ('Text', 'Text (String)'),
        ('LongText', 'Long Text'),
        ('Int', 'Integer'),
        ('Float', 'Float/Decimal'),
        ('Percent', 'Percentage'),
        ('Date', 'Date'),
        ('Datetime', 'Datetime'),
        ('Time', 'Time'),
        ('Boolean', 'Boolean/Checkbox'),
        ('Select', 'Select'),
        ('Link', 'Link to DocType'),
        ('ChildTable', 'Child Table'),
        ('JSON', 'JSON Data'),
    ]

    # Relationships
    doctype = models.ForeignKey(
        MetaDoctype,
        on_delete=models.CASCADE,
        related_name='fields',
    )

    # Identification
    fieldname = models.CharField(
        max_length=255,
        help_text="Unique field name (snake_case)",
    )
    label = models.CharField(
        max_length=255,
        help_text="Human-readable field label",
    )

    # Type and properties
    fieldtype = models.CharField(
        max_length=50,
        choices=FIELDTYPE_CHOICES,
        help_text="Data type of the field",
    )
    
    # For Select and Link fields
    options = models.TextField(
        blank=True,
        help_text="Options for Select (newline-separated) or reference DocType for Link",
    )

    # Validation and behavior
    required = models.BooleanField(
        default=False,
        help_text="Field is mandatory",
    )
    read_only = models.BooleanField(
        default=False,
        help_text="Field is read-only",
    )
    hidden = models.BooleanField(
        default=False,
        help_text="Field is hidden from forms",
    )

    # For display
    position = models.IntegerField(
        default=0,
        help_text="Display order in form",
    )

    # Admin panel configuration
    in_list_display = models.BooleanField(
        default=False,
        help_text="Show in admin list view",
    )
    in_list_filter = models.BooleanField(
        default=False,
        help_text="Allow filtering by this field in admin",
    )
    in_search_fields = models.BooleanField(
        default=False,
        help_text="Include in admin search",
    )
    is_readonly = models.BooleanField(
        default=False,
        help_text="Make field read-only in admin",
    )

    # Soft delete
    deleted = models.BooleanField(
        default=False,
        help_text="Field is deleted",
    )

    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'meta'
        db_table = 'core_doctype_meta_field'
        unique_together = [['doctype', 'fieldname']]
        ordering = ['position', 'created_at']

    def __str__(self):
        return f"{self.doctype.name}.{self.fieldname}"

    def get_python_type(self):
        """Get Python type for this field."""
        type_mapping = {
            'Text': str,
            'LongText': str,
            'Int': int,
            'Float': float,
            'Percent': float,
            'Date': 'date',
            'Datetime': 'datetime',
            'Time': 'time',
            'Boolean': bool,
            'Select': str,
            'Link': str,
            'ChildTable': 'relation',
            'JSON': dict,
        }
        return type_mapping.get(self.fieldtype, str)

    def get_django_field(self):
        """Get Django field class and kwargs for this field."""
        field_mapping = {
            'Text': ('CharField', {'max_length': 255}),
            'LongText': ('TextField', {}),
            'Int': ('IntegerField', {}),
            'Float': ('DecimalField', {'max_digits': 12, 'decimal_places': 2}),
            'Percent': ('DecimalField', {'max_digits': 5, 'decimal_places': 2}),
            'Date': ('DateField', {}),
            'Datetime': ('DateTimeField', {}),
            'Time': ('TimeField', {}),
            'Boolean': ('BooleanField', {'default': False}),
            'Select': ('CharField', {'max_length': 255, 'choices': []}),
            'Link': ('CharField', {'max_length': 255}),
            'ChildTable': ('ForeignKey', {}),
            'JSON': ('JSONField', {'default': dict, 'blank': True}),
        }
        return field_mapping.get(self.fieldtype, ('CharField', {'max_length': 255}))
