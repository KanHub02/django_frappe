"""
Dynamic admin registration for generated DocTypes.
Automatically registers generated models in Django admin.
"""
import logging
from django.contrib import admin
from django.db import models
from django.utils.html import format_html

logger = logging.getLogger(__name__)


class DynamicModelAdmin(admin.ModelAdmin):
    """Generic admin for dynamically generated models."""
    
    list_per_page = 25
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._configure_admin_options()
    
    def _configure_admin_options(self):
        """Configure admin options based on model fields and MetaField settings."""
        from core_doctype.meta.models import MetaDoctype, MetaField
        
        opts = self.model._meta
        doctype_name = opts.model_name
        
        # Try to get MetaDoctype for this model
        try:
            meta_doctype = MetaDoctype.objects.get(name=doctype_name)
            meta_fields = meta_doctype.get_fields()
            
            # Build admin config from MetaField settings
            list_display = []
            list_filter = []
            search_fields = []
            readonly = []
            
            for meta_field in meta_fields:
                field_name = meta_field.fieldname
                
                # Check field exists in model
                if not hasattr(self.model, field_name):
                    continue
                
                # list_display
                if meta_field.in_list_display:
                    list_display.append(field_name)
                
                # list_filter - validate field type
                if meta_field.in_list_filter:
                    field = opts.get_field(field_name)
                    if isinstance(field, (models.BooleanField, models.CharField, models.DateField)):
                        list_filter.append(field_name)
                
                # search_fields - validate field type
                if meta_field.in_search_fields:
                    field = opts.get_field(field_name)
                    if isinstance(field, (models.CharField, models.TextField)):
                        search_fields.append(field_name)
                
                # readonly_fields
                if meta_field.is_readonly:
                    readonly.append(field_name)
            
            # Add system readonly fields
            for field_name in ['id', 'created_at', 'updated_at', 'created_by', 'submitted_at']:
                if field_name in [f.name for f in opts.get_fields()] and field_name not in readonly:
                    readonly.append(field_name)
            
            self.list_display = tuple(list_display) if list_display else ('__str__',)
            self.list_filter = tuple(list_filter) if list_filter else ()
            self.search_fields = tuple(search_fields) if search_fields else ()
            self.readonly_fields = tuple(readonly) if readonly else ()
            
            logger.debug(f"Configured admin for {doctype_name} from MetaDoctype")
            
        except MetaDoctype.DoesNotExist:
            # Fall back to automatic configuration
            self._configure_auto_options()
    
    def _configure_auto_options(self):
        """Auto-configure admin options when MetaDoctype not found."""
        opts = self.model._meta
        
        # Configure list_display
        fields = []
        for field in opts.get_fields()[:4]:
            if not isinstance(field, (models.ManyToOneRel, models.ManyToManyRel)):
                fields.append(field.name)
        
        if 'status' in [f.name for f in opts.get_fields()]:
            fields.append('status')
        if 'created_at' in [f.name for f in opts.get_fields()]:
            fields.append('created_at')
        
        self.list_display = tuple(fields) if fields else ('__str__',)
        
        # Configure list_filter
        filters = []
        for field in opts.get_fields():
            if isinstance(field, (models.BooleanField, models.CharField)):
                if field.name not in ['name', 'id']:
                    filters.append(field.name)
        self.list_filter = tuple(filters) if filters else ()
        
        # Configure search_fields
        search = []
        for field in opts.get_fields():
            if isinstance(field, (models.CharField, models.TextField)):
                search.append(field.name)
        self.search_fields = tuple(search) if search else ()
        
        # Configure readonly_fields
        readonly = []
        for field_name in ['id', 'created_at', 'updated_at', 'created_by', 'submitted_at']:
            if field_name in [f.name for f in opts.get_fields()]:
                readonly.append(field_name)
        self.readonly_fields = tuple(readonly)
    
    def get_list_display(self, request):
        """Return configured list_display."""
        return self.list_display
    
    def get_list_filter(self, request):
        """Return configured list_filter."""
        return self.list_filter
    
    def get_search_fields(self, request):
        """Return configured search_fields."""
        return self.search_fields
    
    def get_readonly_fields(self, request, obj=None):
        """Return configured readonly_fields."""
        return self.readonly_fields
    
    def changelist_view(self, request, extra_context=None):
        """Override to set dynamic attributes."""
        self.list_display = self.get_list_display(request)
        self.list_filter = self.get_list_filter(request)
        self.search_fields = self.get_search_fields(request)
        self.readonly_fields = self.get_readonly_fields(request)
        
        return super().changelist_view(request, extra_context)
    
    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        """Override to set dynamic attributes."""
        self.readonly_fields = self.get_readonly_fields(request)
        
        return super().changeform_view(request, object_id, form_url, extra_context)


def register_dynamic_model(model_class, model_name=None, admin_class=None):
    """
    Register a dynamically generated model in Django admin.
    
    Args:
        model_class: The Django model class to register
        model_name: Optional custom name for admin display
        admin_class: Optional custom admin class (defaults to DynamicModelAdmin)
    """
    try:
        # Check if already registered
        if admin.site.is_registered(model_class):
            logger.debug(f"Model {model_class.__name__} already registered")
            return
        
        # Use provided admin class or default
        if admin_class is None:
            admin_class = DynamicModelAdmin
        
        # Register the model
        admin.site.register(model_class, admin_class)
        logger.info(f"✓ Registered {model_class.__name__} in admin")
    
    except Exception as e:
        logger.error(f"✗ Failed to register {model_class.__name__}: {str(e)}")


def register_app_doctypes(app_name, registry_dict):
    """
    Register all DocType models for a specific app in admin.
    
    Args:
        app_name: The app name (e.g., 'crm', 'sales')
        registry_dict: Dictionary of {model_name: model_class}
    """
    count = 0
    for model_name, model_class in registry_dict.items():
        try:
            register_dynamic_model(model_class)
            count += 1
        except Exception as e:
            logger.error(f"Failed to register {app_name}.{model_name}: {str(e)}")
    
    if count > 0:
        logger.info(f"✓ Registered {count} models from app '{app_name}'")
