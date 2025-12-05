"""
Base Doctype model that implements lifecycle hooks similar to Frappe.
"""
import uuid
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from core_doctype.utils.exceptions import ValidationError


class BaseDoctype(models.Model):
    """
    Abstract base class for all DocType documents.
    Implements lifecycle hooks and state management.
    """

    class Meta:
        abstract = True

    # Core fields
    name = models.CharField(max_length=255, unique=True, primary_key=False, db_index=True)
    doctype = models.CharField(max_length=255, editable=False, default='')
    
    # Status management
    status = models.CharField(
        max_length=50,
        choices=[
            ('Draft', 'Draft'),
            ('Submitted', 'Submitted'),
            ('Cancelled', 'Cancelled'),
        ],
        default='Draft',
    )
    
    # Audit fields
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='%(class)s_created',
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='%(class)s_updated',
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField(auto_now=True)
    
    # Submission tracking
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='%(class)s_submitted',
        null=True,
        blank=True,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._in_save_hook = False

    def save(self, *args, **kwargs):
        """
        Override save to implement lifecycle hooks.
        Order: before_validate -> validate -> before_save -> after_save
        """
        if not self._in_save_hook:
            self._in_save_hook = True
            try:
                # Set doctype if not set
                if not self.doctype:
                    self.doctype = self.__class__.__name__

                # Generate name if not provided
                if not self.name:
                    self.autoname()

                # Call lifecycle hooks
                self.before_validate()
                self.validate()
                self.before_save()

                # Perform actual save
                super().save(*args, **kwargs)

                # Call post-save hooks
                self.after_save()
            finally:
                self._in_save_hook = False
        else:
            # Prevent infinite recursion in after_save
            super().save(*args, **kwargs)

    def autoname(self):
        """
        Generate unique name if not provided.
        Default format: DocumentName-xxxxxx
        Override in subclasses for custom naming.
        """
        if not self.name:
            self.name = f"{self.doctype}-{uuid.uuid4().hex[:6].upper()}"

    def before_validate(self):
        """Hook called before validation. Override in subclasses."""
        pass

    def validate(self):
        """
        Hook for business logic validation.
        Override in subclasses to add custom validation.
        Raise ValidationError if validation fails.
        """
        pass

    def before_save(self):
        """Hook called before save to database. Override in subclasses."""
        pass

    def after_save(self):
        """Hook called after save to database. Override in subclasses."""
        pass

    def before_submit(self):
        """Hook called before submission. Override in subclasses."""
        pass

    def on_submit(self):
        """Hook called after submission. Override in subclasses."""
        pass

    def before_cancel(self):
        """Hook called before cancellation. Override in subclasses."""
        pass

    def on_cancel(self):
        """Hook called after cancellation. Override in subclasses."""
        pass

    def submit(self, user=None):
        """
        Submit document: Draft -> Submitted
        """
        if self.status != 'Draft':
            raise ValidationError(f"Only Draft documents can be submitted, current status: {self.status}")

        self.before_submit()
        self.status = 'Submitted'
        self.submitted_by = user
        self.submitted_at = timezone.now()
        self.save()
        self.on_submit()

    def cancel(self, user=None):
        """
        Cancel document: Submitted -> Cancelled
        """
        if self.status != 'Submitted':
            raise ValidationError(f"Only Submitted documents can be cancelled, current status: {self.status}")

        self.before_cancel()
        self.status = 'Cancelled'
        self.save()
        self.on_cancel()

    def amend(self):
        """
        Create amended copy: Cancelled -> Draft (new copy)
        """
        if self.status != 'Cancelled':
            raise ValidationError(f"Only Cancelled documents can be amended, current status: {self.status}")

        # Store old pk to distinguish original document
        original_pk = self.pk
        
        # Create a new instance with same data but Draft status
        self.pk = None
        self.name = None
        self.status = 'Draft'
        self.submitted_by = None
        self.submitted_at = None
        self.save()
        
        return self

    def __str__(self):
        return f"{self.doctype} - {self.name}"

    class Meta:
        abstract = True
