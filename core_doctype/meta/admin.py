"""
Django admin interface for MetaDoctype and MetaField.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from core_doctype.meta.models import MetaDoctype, MetaField
from core_doctype.builder.builder import DoctypeBuilder


class MetaFieldInline(admin.TabularInline):
    """Inline admin for MetaField."""
    model = MetaField
    fields = ('fieldname', 'label', 'fieldtype', 'required', 'read_only', 'hidden', 'in_list_display', 'in_list_filter', 'in_search_fields', 'position')
    extra = 1
    ordering = ['position']


@admin.register(MetaDoctype)
class MetaDoctypeAdmin(admin.ModelAdmin):
    """Admin interface for MetaDoctype."""

    list_display = (
        'name',
        'label',
        'app',
        'doctype',
        'has_child_table',
        'is_generated_status',
        'created_at',
        'actions_display',
    )
    list_filter = ('is_generated', 'has_child_table', 'doctype', 'app', 'created_at')
    search_fields = ('name', 'label', 'description', 'app')
    readonly_fields = (
        'is_generated',
        'last_generated',
        'created_at',
        'updated_at',
        'field_preview',
    )
    
    actions = ['generate_doctype']

    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'label', 'app', 'doctype', 'description'),
        }),
        ('Возможности', {
            'fields': ('has_child_table', 'has_workflow', 'has_permissions'),
        }),
        ('Статус', {
            'fields': ('is_generated', 'last_generated'),
            'classes': ('collapse',),
        }),
        ('Аудит', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    inlines = [MetaFieldInline]

    def is_generated_status(self, obj):
        """Display generated status with icon."""
        if obj.is_generated:
            return format_html(
                '<span style="color: green;">✓ Сгенерирована</span>'
            )
        return format_html(
            '<span style="color: red;">✗ Не сгенерирована</span>'
        )
    is_generated_status.short_description = 'Статус'

    def field_preview(self, obj):
        """Preview of fields in DocType."""
        fields = obj.get_fields()
        if not fields:
            return 'Нет полей'

        html = '<table style="width: 100%; border-collapse: collapse;">'
        html += '<tr style="background: #f0f0f0;"><th>Имя</th><th>Тип</th><th>Обязательное</th></tr>'

        for field in fields:
            html += f'<tr><td>{field.fieldname}</td>'
            html += f'<td>{field.get_fieldtype_display()}</td>'
            html += f'<td>{"Да" if field.required else "Нет"}</td></tr>'

        html += '</table>'
        return format_html(html)
    field_preview.short_description = 'Предпросмотр полей'

    def actions_display(self, obj):
        """Display action buttons."""
        if obj.is_generated:
            html = f'<a class="button" href="?regenerate={obj.id}">Переген.</a>'
        else:
            html = f'<a class="button" href="?generate={obj.id}">Генерировать</a>'
        return format_html(html)
    actions_display.short_description = 'Действия'
    
    def get_queryset(self, request):
        """Handle generate/regenerate query parameters."""
        qs = super().get_queryset(request)
        
        # Check for generate action
        generate_id = request.GET.get('generate')
        regenerate_id = request.GET.get('regenerate')
        
        if generate_id or regenerate_id:
            doctype_id = generate_id or regenerate_id
            try:
                doctype = MetaDoctype.objects.get(id=doctype_id)
                if doctype.fields.exists():
                    DoctypeBuilder.generate_complete(doctype)
                    from django.contrib import messages
                    messages.success(
                        request,
                        f'✓ Модель для DocType "{doctype.label}" успешно сгенерирована!'
                    )
                else:
                    from django.contrib import messages
                    messages.warning(
                        request,
                        f'⚠ В DocType "{doctype.label}" нет полей для генерации'
                    )
            except Exception as e:
                from django.contrib import messages
                messages.error(
                    request,
                    f'✗ Ошибка при генерации: {str(e)}'
                )
        
        return qs

    def get_form(self, request, obj=None, **kwargs):
        """Add custom button to the form."""
        form = super().get_form(request, obj, **kwargs)
        return form
    
    def get_urls(self):
        """Add custom URL for generate action."""
        from django.urls import path
        
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:doctype_id>/generate/',
                self.admin_site.admin_view(self.generate_view),
                name='meta_metadoctype_generate',
            ),
        ]
        return custom_urls + urls
    
    def generate_view(self, request, doctype_id):
        """Handle generate action."""
        from django.http import HttpResponseRedirect
        from django.contrib import messages
        
        try:
            doctype = MetaDoctype.objects.get(id=doctype_id)
            
            if not doctype.fields.exists():
                messages.warning(
                    request,
                    f'⚠ В DocType "{doctype.label}" нет полей для генерации'
                )
            else:
                DoctypeBuilder.generate_complete(doctype)
                messages.success(
                    request,
                    f'✓ Модель для DocType "{doctype.label}" успешно сгенерирована!'
                )
        except MetaDoctype.DoesNotExist:
            messages.error(request, '✗ DocType не найден')
        except Exception as e:
            messages.error(
                request,
                f'✗ Ошибка при генерации: {str(e)}'
            )
        
        return HttpResponseRedirect(f'/admin/meta/metadoctype/{doctype_id}/change/')

    def delete_model(self, request, obj):
        """Delete and unregister model."""
        from core_doctype.builder.registry import DoctypeRegistry

        # Unregister from registry
        DoctypeRegistry.unregister_model(obj.name)

        super().delete_model(request, obj)
    
    def generate_doctype(self, request, queryset):
        """Action to generate selected DocTypes."""
        from django.contrib import messages
        
        success_count = 0
        error_count = 0
        
        for doctype in queryset:
            if not doctype.fields.exists():
                messages.warning(
                    request,
                    f'⚠ В DocType "{doctype.label}" нет полей для генерации'
                )
                continue
            
            try:
                DoctypeBuilder.generate_complete(doctype)
                success_count += 1
            except Exception as e:
                messages.error(
                    request,
                    f'✗ Ошибка при генерации "{doctype.label}": {str(e)}'
                )
                error_count += 1
        
        if success_count > 0:
            messages.success(
                request,
                f'✓ Успешно сгенерировано {success_count} DocType(ов)'
            )
        
        if error_count > 0:
            messages.error(
                request,
                f'✗ Ошибки при генерации {error_count} DocType(ов)'
            )
    
    generate_doctype.short_description = '🔨 Генерировать выбранные DocType'


@admin.register(MetaField)
class MetaFieldAdmin(admin.ModelAdmin):
    """Admin interface for MetaField."""

    list_display = (
        'fieldname',
        'label',
        'doctype',
        'fieldtype',
        'required',
        'admin_config_status',
        'position',
    )
    list_filter = ('fieldtype', 'required', 'in_list_display', 'in_list_filter', 'in_search_fields', 'doctype', 'created_at')
    search_fields = ('fieldname', 'label', 'doctype__name')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Основная информация', {
            'fields': ('doctype', 'fieldname', 'label', 'fieldtype'),
        }),
        ('Опции', {
            'fields': ('options',),
            'classes': ('collapse',),
        }),
        ('Свойства', {
            'fields': ('required', 'read_only', 'hidden', 'position'),
        }),
        ('Конфигурация админ-панели', {
            'fields': ('in_list_display', 'in_list_filter', 'in_search_fields', 'is_readonly'),
            'description': 'Управляйте отображением поля в Django admin',
        }),
        ('Аудит', {
            'fields': ('created_at', 'updated_at', 'deleted'),
            'classes': ('collapse',),
        }),
    )

    def admin_config_status(self, obj):
        """Display admin configuration status."""
        statuses = []
        if obj.in_list_display:
            statuses.append('📋')
        if obj.in_list_filter:
            statuses.append('🔍')
        if obj.in_search_fields:
            statuses.append('🔎')
        if obj.is_readonly:
            statuses.append('🔒')
        
        return ' '.join(statuses) if statuses else '—'
    admin_config_status.short_description = 'Админ конфиг'

    def get_fieldtype_display(self):
        """Display fieldtype label."""
        return self.get_fieldtype_display()
