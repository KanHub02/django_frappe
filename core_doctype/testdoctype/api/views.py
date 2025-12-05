"""
DRF Views for TestDocument API.
"""
from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from django.shortcuts import get_object_or_404

from core_doctype.testdoctype.models import TestDocument, TestDocumentRow
from core_doctype.testdoctype.api.serializers import (
    TestDocumentSerializer,
    TestDocumentCreateSerializer,
    TestDocumentUpdateSerializer,
    TestDocumentRowCreateSerializer,
    TestDocumentRowSerializer,
    WorkflowActionSerializer,
)
from core_doctype.testdoctype.logic.permissions import TestDocumentPermissions
from core_doctype.testdoctype.logic.workflow import TestDocumentWorkflow
from core_doctype.utils.exceptions import ValidationError, PermissionError, InvalidTransition


class TestDocumentViewSet(viewsets.ModelViewSet):
    """
    API ViewSet for TestDocument.
    
    Endpoints:
    - GET /api/testdocument/ - List all documents
    - POST /api/testdocument/ - Create new document
    - GET /api/testdocument/{id}/ - Get document details
    - PUT /api/testdocument/{id}/ - Update document
    - DELETE /api/testdocument/{id}/ - Delete document (soft)
    - POST /api/testdocument/{id}/submit/ - Submit document
    - POST /api/testdocument/{id}/cancel/ - Cancel document
    - POST /api/testdocument/{id}/amend/ - Amend document
    - POST /api/testdocument/{id}/rows/ - Add row
    - GET /api/testdocument/{id}/rows/ - List rows
    """

    queryset = TestDocument.objects.all()
    serializer_class = TestDocumentSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'name'

    def get_serializer_class(self):
        """Choose serializer based on action."""
        if self.action == 'create':
            return TestDocumentCreateSerializer
        elif self.action == 'update' or self.action == 'partial_update':
            return TestDocumentUpdateSerializer
        return TestDocumentSerializer

    def get_queryset(self):
        """
        Filter queryset based on user permissions.
        Users can only see documents they created or are admin.
        """
        user = self.request.user
        if user.is_superuser:
            return TestDocument.objects.all()
        return TestDocument.objects.filter(created_by=user)

    def perform_create(self, serializer):
        """
        Create document with current user.
        """
        doc = serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        """
        Update document with permission check.
        """
        doc = self.get_object()

        # Check permission
        perm_manager = TestDocumentPermissions()
        try:
            perm_manager.assert_can_write(self.request.user, doc)
        except PermissionError as e:
            raise serializers.ValidationError(str(e))

        serializer.save(updated_by=self.request.user)

    def perform_destroy(self, instance):
        """
        Mark document as Cancelled instead of deleting.
        """
        if instance.status != 'Submitted':
            instance.delete()
        else:
            raise serializers.ValidationError("Cannot delete submitted documents, use cancel action instead")

    @action(detail=True, methods=['post'])
    def submit(self, request, name=None):
        """
        Submit document: Draft -> Submitted
        
        POST /api/testdocument/{name}/submit/
        """
        doc = self.get_object()

        # Check permission
        perm_manager = TestDocumentPermissions()
        try:
            perm_manager.assert_can_submit(request.user, doc)
        except PermissionError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            # Validate document
            doc.validate()
            
            # Apply workflow transition
            workflow = TestDocumentWorkflow()
            workflow.apply(doc, 'Submitted', user=request.user)

            serializer = self.get_serializer(doc)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except InvalidTransition as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=['post'])
    def cancel(self, request, name=None):
        """
        Cancel document: Submitted -> Cancelled
        
        POST /api/testdocument/{name}/cancel/
        """
        doc = self.get_object()

        # Check permission
        perm_manager = TestDocumentPermissions()
        try:
            perm_manager.assert_can_cancel(request.user, doc)
        except PermissionError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            workflow = TestDocumentWorkflow()
            workflow.apply(doc, 'Cancelled', user=request.user)

            serializer = self.get_serializer(doc)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except InvalidTransition as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=['post'])
    def amend(self, request, name=None):
        """
        Amend document: Create copy from Cancelled
        
        POST /api/testdocument/{name}/amend/
        """
        doc = self.get_object()

        if doc.status != 'Cancelled':
            return Response(
                {'error': 'Only cancelled documents can be amended'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Create amended copy
            new_doc = doc.amend()
            serializer = self.get_serializer(new_doc)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=['post', 'get'])
    def rows(self, request, name=None):
        """
        Manage document rows (child table).
        
        GET /api/testdocument/{name}/rows/ - List rows
        POST /api/testdocument/{name}/rows/ - Add row
        """
        doc = self.get_object()

        if request.method == 'GET':
            rows = TestDocumentRow.objects.filter(parent=doc).order_by('row_index')
            serializer = TestDocumentRowSerializer(rows, many=True)
            return Response(serializer.data)

        elif request.method == 'POST':
            # Check permission to edit
            perm_manager = TestDocumentPermissions()
            try:
                perm_manager.assert_can_write(request.user, doc)
            except PermissionError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_403_FORBIDDEN,
                )

            # Create row
            serializer = TestDocumentRowCreateSerializer(data=request.data)
            if serializer.is_valid():
                row = TestDocumentRow.objects.create(parent=doc, **serializer.validated_data)
                row_serializer = TestDocumentRowSerializer(row)
                return Response(row_serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['put', 'patch'])
    def update_row(self, request, name=None, row_id=None):
        """
        Update specific row.
        
        PUT /api/testdocument/{name}/rows/{row_id}/
        """
        doc = self.get_object()

        # Check permission
        perm_manager = TestDocumentPermissions()
        try:
            perm_manager.assert_can_write(request.user, doc)
        except PermissionError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_403_FORBIDDEN,
            )

        row = get_object_or_404(TestDocumentRow, id=row_id, parent=doc)
        serializer = TestDocumentRowCreateSerializer(row, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            row_serializer = TestDocumentRowSerializer(row)
            return Response(row_serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['delete'])
    def delete_row(self, request, name=None, row_id=None):
        """
        Delete specific row.
        
        DELETE /api/testdocument/{name}/rows/{row_id}/
        """
        doc = self.get_object()

        # Check permission
        perm_manager = TestDocumentPermissions()
        try:
            perm_manager.assert_can_write(request.user, doc)
        except PermissionError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_403_FORBIDDEN,
            )

        row = get_object_or_404(TestDocumentRow, id=row_id, parent=doc)
        row.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
