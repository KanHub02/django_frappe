"""
Dynamic API generation for DocTypes.
Creates DRF serializers and ViewSets on the fly.
"""
import logging
from typing import Type
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

logger = logging.getLogger(__name__)


class DynamicSerializerFactory:
    """Factory for generating DRF serializers from model classes."""

    @staticmethod
    def create_serializer(model_class: Type) -> Type:
        """
        Create a serializer class for a model.

        Args:
            model_class: Django model class

        Returns:
            Type: DRF Serializer class
        """
        model_name = model_class.__name__
        model_fields = [f.name for f in model_class._meta.get_fields() if not f.many_to_one]

        # Create serializer
        serializer_class = type(
            f'{model_name}Serializer',
            (serializers.ModelSerializer,),
            {
                'Meta': type('Meta', (), {
                    'model': model_class,
                    'fields': model_fields,
                    'read_only_fields': [
                        'id', 'name', 'doctype', 'created_by',
                        'created_at', 'updated_by', 'updated_at',
                        'submitted_by', 'submitted_at'
                    ],
                }),
            },
        )

        logger.info(f"Created serializer: {serializer_class.__name__}")
        return serializer_class

    @staticmethod
    def create_create_serializer(model_class: Type) -> Type:
        """Create a serializer for create operations."""
        model_name = model_class.__name__
        
        # Get writable fields only
        writable_fields = []
        for field in model_class._meta.get_fields():
            if field.name not in [
                'id', 'name', 'doctype', 'created_by', 'created_at',
                'updated_by', 'updated_at', 'submitted_by', 'submitted_at'
            ]:
                writable_fields.append(field.name)

        serializer_class = type(
            f'{model_name}CreateSerializer',
            (serializers.ModelSerializer,),
            {
                'Meta': type('Meta', (), {
                    'model': model_class,
                    'fields': writable_fields,
                }),
            },
        )

        return serializer_class


class DynamicViewSetFactory:
    """Factory for generating DRF ViewSets from model classes."""

    @staticmethod
    def create_viewset(
        model_class: Type,
        serializer_class: Type = None,
        doctype_name: str = None,
    ) -> Type:
        """
        Create a ViewSet for a model.

        Args:
            model_class: Django model class
            serializer_class: DRF serializer (auto-created if not provided)
            doctype_name: DocType name for display

        Returns:
            Type: DRF ViewSet class
        """
        if serializer_class is None:
            serializer_class = DynamicSerializerFactory.create_serializer(model_class)

        doctype_name = doctype_name or model_class.__name__

        # ViewSet methods
        def get_queryset(self):
            """Filter by user permissions."""
            user = self.request.user
            if user.is_superuser:
                return model_class.objects.all()
            return model_class.objects.filter(created_by=user)

        def get_serializer_class(self):
            """Choose serializer based on action."""
            if self.action == 'create':
                return DynamicSerializerFactory.create_create_serializer(model_class)
            return serializer_class

        def perform_create(self, serializer):
            """Create with current user."""
            serializer.save(created_by=self.request.user)

        def perform_update(self, serializer):
            """Update with current user."""
            serializer.save(updated_by=self.request.user)

        @action(detail=True, methods=['post'])
        def submit(self, request, pk=None):
            """Submit document."""
            doc = self.get_object()
            if doc.status != 'Draft':
                return Response(
                    {'error': f'Only Draft documents can be submitted'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                doc.submit(user=request.user)
                serializer = self.get_serializer(doc)
                return Response(serializer.data)
            except Exception as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        @action(detail=True, methods=['post'])
        def cancel(self, request, pk=None):
            """Cancel document."""
            doc = self.get_object()
            if doc.status != 'Submitted':
                return Response(
                    {'error': f'Only Submitted documents can be cancelled'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                doc.cancel(user=request.user)
                serializer = self.get_serializer(doc)
                return Response(serializer.data)
            except Exception as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Create ViewSet class
        viewset_class = type(
            f'{model_class.__name__}ViewSet',
            (viewsets.ModelViewSet,),
            {
                'queryset': model_class.objects.all(),
                'serializer_class': serializer_class,
                'permission_classes': [IsAuthenticated],
                'lookup_field': 'name',
                'get_queryset': get_queryset,
                'get_serializer_class': get_serializer_class,
                'perform_create': perform_create,
                'perform_update': perform_update,
                'submit': submit,
                'cancel': cancel,
            },
        )

        logger.info(f"Created ViewSet: {viewset_class.__name__}")
        return viewset_class


class DynamicRouter:
    """Router for dynamically registering ViewSets."""

    _registered = {}

    @classmethod
    def register_doctype(
        cls,
        router,
        doctype_name: str,
        model_class: Type,
        serializer_class: Type = None,
    ):
        """
        Register a DocType's ViewSet with the router.

        Args:
            router: DRF DefaultRouter instance
            doctype_name: DocType name
            model_class: Django model class
            serializer_class: DRF serializer (optional)
        """
        # Create ViewSet
        viewset_class = DynamicViewSetFactory.create_viewset(
            model_class,
            serializer_class,
            doctype_name,
        )

        # Register with router
        router.register(
            doctype_name.lower(),
            viewset_class,
            basename=doctype_name.lower(),
        )

        cls._registered[doctype_name] = viewset_class

        logger.info(f"Registered API endpoint: /{doctype_name.lower()}/")

    @classmethod
    def get_registered(cls) -> dict:
        """Get all registered ViewSets."""
        return cls._registered.copy()
