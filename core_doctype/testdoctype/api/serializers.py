"""
DRF Serializers for TestDocument.
"""
from rest_framework import serializers
from core_doctype.testdoctype.models import TestDocument, TestDocumentRow


class TestDocumentRowSerializer(serializers.ModelSerializer):
    """Serializer for TestDocumentRow (child table)."""

    line_total = serializers.SerializerMethodField()

    class Meta:
        model = TestDocumentRow
        fields = ['id', 'item_name', 'quantity', 'value', 'description', 'row_index', 'line_total']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_line_total(self, obj):
        """Calculate line total."""
        return float(obj.line_total)


class TestDocumentSerializer(serializers.ModelSerializer):
    """Serializer for TestDocument."""

    rows = TestDocumentRowSerializer(many=True, read_only=True)
    total_value = serializers.SerializerMethodField()
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    submitted_by_username = serializers.CharField(source='submitted_by.username', read_only=True, allow_null=True)

    class Meta:
        model = TestDocument
        fields = [
            'id',
            'name',
            'doctype',
            'title',
            'description',
            'amount',
            'owner',
            'status',
            'rows',
            'total_value',
            'created_by',
            'created_by_username',
            'created_at',
            'updated_by',
            'updated_at',
            'submitted_by',
            'submitted_by_username',
            'submitted_at',
        ]
        read_only_fields = [
            'id',
            'name',
            'doctype',
            'created_by',
            'created_at',
            'updated_by',
            'updated_at',
            'submitted_by',
            'submitted_at',
        ]

    def get_total_value(self, obj):
        """Calculate total value from all rows."""
        return float(obj.total_value) if hasattr(obj, 'total_value') else 0


class TestDocumentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating TestDocument."""

    class Meta:
        model = TestDocument
        fields = ['title', 'description', 'amount', 'owner']


class TestDocumentUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating TestDocument."""

    class Meta:
        model = TestDocument
        fields = ['title', 'description', 'amount', 'owner']


class TestDocumentRowCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating TestDocumentRow."""

    class Meta:
        model = TestDocumentRow
        fields = ['item_name', 'quantity', 'value', 'description', 'row_index']


class WorkflowActionSerializer(serializers.Serializer):
    """Serializer for workflow actions (submit, cancel)."""

    action = serializers.CharField(max_length=50)
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate_action(self, value):
        """Validate action is one of allowed values."""
        allowed = ['submit', 'cancel', 'amend']
        if value not in allowed:
            raise serializers.ValidationError(f"Action must be one of {allowed}")
        return value
