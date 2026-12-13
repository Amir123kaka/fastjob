from django.contrib import admin
from django.utils import timezone
from .models import Project, Proposal, Category, Settlement


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'projects_count')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

    def projects_count(self, obj):
        return obj.projects.count()
    projects_count.short_description = 'تعداد پروژه'


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'client', 'freelancer', 'status',
        'min_price', 'max_price', 'deadline',
        'is_urgent', 'proposals_count', 'created_at',
    )
    list_filter = ('status', 'is_urgent', 'category', 'created_at')
    search_fields = ('title', 'description', 'client__username', 'freelancer__username')
    readonly_fields = ('created_at', 'updated_at', 'proposals_count')
    list_editable = ('status',)
    date_hierarchy = 'created_at'
    raw_id_fields = ('client', 'freelancer')
    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': ('title', 'description', 'category', 'status')
        }),
        ('بودجه و زمان', {
            'fields': ('min_price', 'max_price', 'deadline', 'is_urgent')
        }),
        ('افراد', {
            'fields': ('client', 'freelancer')
        }),
        ('اطلاعات سیستمی', {
            'fields': ('proposals_count', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Proposal)
class ProposalAdmin(admin.ModelAdmin):
    list_display = (
        'freelancer', 'project', 'proposed_price',
        'estimated_days', 'status', 'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('freelancer__username', 'project__title', 'description')
    readonly_fields = ('created_at', 'updated_at', 'responded_at')
    raw_id_fields = ('project', 'freelancer')
    date_hierarchy = 'created_at'


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = (
        'project', 'freelancer', 'amount',
        'site_fee', 'net_amount', 'status', 'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('project__title', 'freelancer__username', 'card_number')
    readonly_fields = ('site_fee', 'net_amount', 'created_at', 'approved_at', 'paid_at')
    raw_id_fields = ('project', 'freelancer')
    date_hierarchy = 'created_at'
    actions = ['mark_as_paid']

    @admin.action(description='علامت‌گذاری به عنوان پرداخت شده')
    def mark_as_paid(self, request, queryset):
        queryset.update(status='paid', paid_at=timezone.now())