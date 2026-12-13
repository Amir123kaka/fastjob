from django.contrib import admin
from django.utils import timezone
from .models import ContactMessage


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'status', 'created_at', 'replied_at')
    list_filter = ('status', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('created_at', 'updated_at', 'user')
    date_hierarchy = 'created_at'

    fieldsets = (
        ('اطلاعات فرستنده', {
            'fields': ('name', 'email', 'phone', 'user')
        }),
        ('پیام', {
            'fields': ('subject', 'message', 'created_at')
        }),
        ('پاسخ', {
            'fields': ('status', 'admin_reply', 'replied_at', 'replied_by')
        }),
    )

    actions = ['mark_as_read', 'mark_as_archived']

    @admin.action(description='علامت‌گذاری به‌عنوان خوانده‌شده')
    def mark_as_read(self, request, queryset):
        queryset.update(status='read')

    @admin.action(description='بایگانی')
    def mark_as_archived(self, request, queryset):
        queryset.update(status='archived')

    def save_model(self, request, obj, form, change):
        if obj.admin_reply and not obj.replied_at:
            obj.replied_at = timezone.now()
            obj.replied_by = request.user
            obj.status = 'replied'
        super().save_model(request, obj, form, change)
        