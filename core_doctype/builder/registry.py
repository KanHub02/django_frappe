"""
Global registry for dynamically created DocTypes.
"""
import logging
from typing import Dict, Type

logger = logging.getLogger(__name__)


class DoctypeRegistry:
    """
    Global registry to store and manage dynamically generated DocType models.
    Acts as a central repository for dynamic model access.
    """

    _models: Dict[str, Type] = {}
    _serializers: Dict[str, Type] = {}
    _viewsets: Dict[str, Type] = {}

    @classmethod
    def register_model(cls, doctype_name: str, model_class: Type):
        """
        Register a dynamically generated model.

        Args:
            doctype_name (str): Name of the DocType
            model_class (Type): Django model class
        """
        cls._models[doctype_name] = model_class
        logger.info(f"Registered model: {doctype_name} -> {model_class.__name__}")

    @classmethod
    def register_serializer(cls, doctype_name: str, serializer_class: Type):
        """
        Register a serializer for a DocType.

        Args:
            doctype_name (str): Name of the DocType
            serializer_class (Type): DRF serializer class
        """
        cls._serializers[doctype_name] = serializer_class
        logger.info(f"Registered serializer: {doctype_name}")

    @classmethod
    def register_viewset(cls, doctype_name: str, viewset_class: Type):
        """
        Register a ViewSet for a DocType.

        Args:
            doctype_name (str): Name of the DocType
            viewset_class (Type): DRF ViewSet class
        """
        cls._viewsets[doctype_name] = viewset_class
        logger.info(f"Registered ViewSet: {doctype_name}")

    @classmethod
    def get_model(cls, doctype_name: str) -> Type:
        """
        Retrieve a registered model.

        Args:
            doctype_name (str): Name of the DocType

        Returns:
            Type: The model class or None if not found

        Raises:
            KeyError: If model not found
        """
        if doctype_name not in cls._models:
            raise KeyError(f"Model not registered: {doctype_name}")
        return cls._models[doctype_name]

    @classmethod
    def get_serializer(cls, doctype_name: str) -> Type:
        """Get registered serializer."""
        if doctype_name not in cls._serializers:
            raise KeyError(f"Serializer not registered: {doctype_name}")
        return cls._serializers[doctype_name]

    @classmethod
    def get_viewset(cls, doctype_name: str) -> Type:
        """Get registered ViewSet."""
        if doctype_name not in cls._viewsets:
            raise KeyError(f"ViewSet not registered: {doctype_name}")
        return cls._viewsets[doctype_name]

    @classmethod
    def has_model(cls, doctype_name: str) -> bool:
        """Check if model is registered."""
        return doctype_name in cls._models

    @classmethod
    def get_all_models(cls) -> Dict[str, Type]:
        """Get all registered models."""
        return cls._models.copy()

    @classmethod
    def unregister_model(cls, doctype_name: str):
        """Unregister a model."""
        if doctype_name in cls._models:
            del cls._models[doctype_name]
            logger.info(f"Unregistered model: {doctype_name}")

    @classmethod
    def unregister_all(cls):
        """Clear all registrations."""
        cls._models.clear()
        cls._serializers.clear()
        cls._viewsets.clear()
        logger.info("Cleared all registrations")
