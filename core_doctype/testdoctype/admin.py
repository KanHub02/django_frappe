# """
# Django admin configuration for TestDocument.
# """
# from django.contrib import admin
# from core_doctype.testdoctype.models import TestDocument, TestDocumentRow


# class TestDocumentRowInline(admin.TabularInline):
#     """Inline admin for TestDocumentRow."""
#     model = TestDocumentRow
#     fields = ('item_name', 'quantity', 'value', 'description', 'row_index')
#     extra = 1


# @admin.register(TestDocument)
# class TestDocumentAdmin(admin.ModelAdmin):
#     """Admin interface for TestDocument."""
#     list_display = ('name', 'title', 'status', 'amount', 'created_at', 'owner')
#     list_filter = ('status', 'created_at')
#     search_fields = ('name', 'title', 'owner')
#     readonly_fields = ('name', 'doctype', 'created_by', 'created_at', 'updated_by', 'updated_at', 'submitted_by', 'submitted_at')
    
#     fieldsets = (
#         ('Document Info', {
#             'fields': ('name', 'doctype', 'status', 'title'),
#         }),
#         ('Details', {
#             'fields': ('description', 'amount', 'owner'),
#         }),
#         ('Audit', {
#             'fields': ('created_by', 'created_at', 'updated_by', 'updated_at'),
#         }),
#         ('Submission', {
#             'fields': ('submitted_by', 'submitted_at'),
#         }),
#     )
    
#     inlines = [TestDocumentRowInline]
    
#     def get_readonly_fields(self, request, obj=None):
#         """Make fields read-only when document is submitted."""
#         readonly = list(self.readonly_fields)
#         if obj and obj.status == 'Submitted':
#             readonly.extend(['title', 'description', 'amount', 'owner'])
#         return readonly


# @admin.register(TestDocumentRow)
# class TestDocumentRowAdmin(admin.ModelAdmin):
#     """Admin interface for TestDocumentRow."""
#     list_display = ('id', 'parent', 'item_name', 'quantity', 'value', 'line_total')
#     list_filter = ('created_at', 'parent')
#     search_fields = ('item_name', 'parent__name')
#     readonly_fields = ('line_total', 'created_at', 'updated_at')
