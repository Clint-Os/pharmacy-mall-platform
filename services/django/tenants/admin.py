"""
Django Admin configuration for Tenant Management
"""

from django.contrib import admin
from django.contrib.gis.admin import OSMGeoAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import Tenant, PharmacyStaff, TenantDomain


@admin.register(Tenant)
class TenantAdmin(OSMGeoAdmin):
    """
    Admin interface for managing pharmacy tenants.
    Uses OSMGeoAdmin for map-based location selection.
    """

    list_display = [
        'name',
        'license_number',
        'compliance_badge',
        'license_status',
        'subscription_tier',
        'is_active',
        'onboarded_at',
    ]

    list_filter = [
        'compliance_status',
        'subscription_tier',
        'is_active',
        'license_verified',
        'onboarded_at',
    ]

    search_fields = [
        'name',
        'legal_entity',
        'license_number',
        'email',
        'phone_number',
    ]

    readonly_fields = [
        'id',
        'schema_name',
        'onboarded_at',
        'activated_at',
        'license_verified_at',
        'created_at',
        'updated_at',
        'staff_count',
    ]

    fieldsets = (
        ('Basic Information', {
            'fields': (
                'id',
                'name',
                'legal_entity',
                'schema_name',
            )
        }),
        ('License & Compliance', {
            'fields': (
                'license_number',
                'license_verified',
                'license_verified_at',
                'license_expiry_date',
                'ema_registration',
                'compliance_status',
                'last_audit_date',
                'next_audit_due',
                'gdpr_data_officer',
            )
        }),
        ('Location', {
            'fields': (
                'location',
                'address',
                'service_radius_km',
            )
        }),
        ('Contact Information', {
            'fields': (
                'phone_number',
                'email',
                'website',
            )
        }),
        ('Business Details', {
            'fields': (
                'opening_hours',
                'services_offered',
                'settings',
            ),
            'classes': ('collapse',)
        }),
        ('Subscription', {
            'fields': (
                'subscription_tier',
                'subscription_expiry',
            )
        }),
        ('Status', {
            'fields': (
                'is_active',
                'onboarded_at',
                'activated_at',
                'staff_count',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = ['activate_tenants', 'suspend_tenants', 'verify_licenses']

    def compliance_badge(self, obj):
        """Display colored badge for compliance status"""
        colors = {
            'ACTIVE': 'green',
            'PENDING': 'orange',
            'SUSPENDED': 'red',
            'UNDER_REVIEW': 'blue',
            'NON_COMPLIANT': 'red',
        }
        color = colors.get(obj.compliance_status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_compliance_status_display()
        )
    compliance_badge.short_description = 'Compliance'

    def license_status(self, obj):
        """Display license verification status"""
        if obj.is_license_expired():
            return format_html(
                '<span style="color: red; font-weight: bold;">⚠ EXPIRED</span>'
            )
        elif obj.license_verified:
            return format_html(
                '<span style="color: green;">✓ Verified</span>'
            )
        else:
            return format_html(
                '<span style="color: orange;">Pending Verification</span>'
            )
    license_status.short_description = 'License Status'

    def staff_count(self, obj):
        """Display number of staff members"""
        count = obj.staff_members.filter(is_active=True).count()
        url = reverse('admin:tenants_pharmacystaff_changelist') + f'?tenant__id__exact={obj.id}'
        return format_html('<a href="{}">{} staff members</a>', url, count)
    staff_count.short_description = 'Staff'

    def activate_tenants(self, request, queryset):
        """Bulk activate tenants"""
        for tenant in queryset:
            tenant.activate()
        self.message_user(request, f'{queryset.count()} tenants activated successfully.')
    activate_tenants.short_description = 'Activate selected tenants'

    def suspend_tenants(self, request, queryset):
        """Bulk suspend tenants"""
        for tenant in queryset:
            tenant.suspend(reason='Bulk suspension by admin')
        self.message_user(request, f'{queryset.count()} tenants suspended.')
    suspend_tenants.short_description = 'Suspend selected tenants'

    def verify_licenses(self, request, queryset):
        """Mark licenses as verified"""
        updated = queryset.update(
            license_verified=True,
            license_verified_at=timezone.now()
        )
        self.message_user(request, f'{updated} licenses verified.')
    verify_licenses.short_description = 'Verify licenses'


@admin.register(PharmacyStaff)
class PharmacyStaffAdmin(admin.ModelAdmin):
    """Admin interface for pharmacy staff members"""

    list_display = [
        'user_full_name',
        'tenant',
        'role',
        'pharmacist_license',
        'license_status',
        'is_active',
        'hire_date',
    ]

    list_filter = [
        'role',
        'is_active',
        'license_verified',
        'employment_type',
        'tenant',
    ]

    search_fields = [
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'pharmacist_license',
    ]

    readonly_fields = [
        'id',
        'license_verified_at',
        'created_at',
        'updated_at',
    ]

    fieldsets = (
        ('User & Tenant', {
            'fields': (
                'id',
                'tenant',
                'user',
            )
        }),
        ('Role & Permissions', {
            'fields': (
                'role',
                'can_approve_prescriptions',
                'can_manage_inventory',
                'can_process_orders',
                'can_manage_staff',
                'can_view_reports',
            )
        }),
        ('Pharmacist License', {
            'fields': (
                'pharmacist_license',
                'pharmacist_license_country',
                'license_expiry',
                'license_verified',
                'license_verified_at',
            ),
            'description': 'Required for PHARMACIST role only'
        }),
        ('Employment', {
            'fields': (
                'employment_type',
                'hire_date',
                'termination_date',
                'is_active',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = ['verify_pharmacist_licenses', 'deactivate_staff']

    def user_full_name(self, obj):
        """Display user's full name"""
        return obj.user.get_full_name() or obj.user.username
    user_full_name.short_description = 'Name'

    def license_status(self, obj):
        """Display pharmacist license status"""
        if obj.role != 'PHARMACIST':
            return '-'

        if obj.is_license_expired():
            return format_html('<span style="color: red;">⚠ EXPIRED</span>')
        elif obj.license_verified:
            return format_html('<span style="color: green;">✓ Verified</span>')
        else:
            return format_html('<span style="color: orange;">Pending</span>')
    license_status.short_description = 'License'

    def verify_pharmacist_licenses(self, request, queryset):
        """Bulk verify pharmacist licenses"""
        pharmacists = queryset.filter(role='PHARMACIST')
        for staff in pharmacists:
            staff.verify_license()
        self.message_user(request, f'{pharmacists.count()} pharmacist licenses verified.')
    verify_pharmacist_licenses.short_description = 'Verify pharmacist licenses'

    def deactivate_staff(self, request, queryset):
        """Bulk deactivate staff members"""
        for staff in queryset:
            staff.deactivate()
        self.message_user(request, f'{queryset.count()} staff members deactivated.')
    deactivate_staff.short_description = 'Deactivate selected staff'


@admin.register(TenantDomain)
class TenantDomainAdmin(admin.ModelAdmin):
    """Admin interface for tenant custom domains"""

    list_display = [
        'domain',
        'tenant',
        'is_primary',
        'is_verified',
        'created_at',
    ]

    list_filter = [
        'is_primary',
        'is_verified',
    ]

    search_fields = [
        'domain',
        'tenant__name',
    ]

    readonly_fields = ['created_at']

    actions = ['verify_domains', 'set_as_primary']

    def verify_domains(self, request, queryset):
        """Mark domains as verified"""
        updated = queryset.update(is_verified=True)
        self.message_user(request, f'{updated} domains verified.')
    verify_domains.short_description = 'Verify selected domains'

    def set_as_primary(self, request, queryset):
        """Set domain as primary"""
        for domain in queryset:
            # Unset other primary domains for this tenant
            TenantDomain.objects.filter(
                tenant=domain.tenant,
                is_primary=True
            ).update(is_primary=False)

            # Set this as primary
            domain.is_primary = True
            domain.save()

        self.message_user(request, f'{queryset.count()} domains set as primary.')
    set_as_primary.short_description = 'Set as primary domain'
