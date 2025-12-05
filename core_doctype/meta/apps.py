"""
AppConfig for core_doctype.meta application.
"""
from django.apps import AppConfig


class MetaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core_doctype.meta'
    verbose_name = 'DocType Meta Definitions'

    def ready(self):
        """Initialize app - load dynamic models and register in admin."""
        from core_doctype.meta.models import MetaDoctype
        from core_doctype.builder.builder import DoctypeBuilder
        from core_doctype.admin_utils import register_dynamic_model
        import logging
        
        logger = logging.getLogger(__name__)
        
        try:
            # Load all generated DocTypes
            generated_doctypes = MetaDoctype.objects.filter(is_generated=True)
            logger.info(f"Loading {generated_doctypes.count()} generated DocTypes...")
            
            for doctype in generated_doctypes:
                try:
                    # Rebuild and register the model
                    model_class = DoctypeBuilder.build_model(doctype)
                    
                    # Build child table if needed
                    child_model_class = None
                    if doctype.has_child_table:
                        child_model_class = DoctypeBuilder.build_child_table_model(
                            doctype,
                            model_class,
                        )
                    
                    # Register in global registry
                    DoctypeBuilder.register_models(doctype, model_class, child_model_class)
                    
                    # Create tables if they don't exist
                    DoctypeBuilder.create_table_in_database(model_class, child_model_class)
                    
                    # Register in Django admin
                    register_dynamic_model(model_class)
                    if child_model_class:
                        register_dynamic_model(child_model_class)
                    
                    logger.info(f"✓ Loaded DocType: {doctype.name}")
                except Exception as e:
                    logger.error(f"✗ Failed to load DocType {doctype.name}: {str(e)}")
        except Exception as e:
            logger.warning(f"Could not load DocTypes during app startup: {str(e)}")
