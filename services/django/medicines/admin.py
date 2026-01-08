"""
Django Admin for Medicine Catalog
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Medicine, MedicineInteraction


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    """Admin interface for managing medicines"""

    list_display = [
        'name',
        'generic_name',
        'strength',
        'classification_badge',
        'atc_code',
        'controlled_badge',
        'is_active',
    ]

    list_filter = [
        'uk_classification',
        'atc_level1',
        'dosage_form',
        'controlled_substance',
        'requires_prescription',
        'is_active',
    ]

    search_fields = [
        'name',
        'generic_name',
        'brand_name',
        'atc_code',
        'gtin',
        'active_ingredients',
    ]

    readonly_fields = ['id', 'created_at', 'updated_at', 'created_by']

    fieldsets = (
        ('Basic Information', {
            'fields': (
                'id',
                'name',
                'generic_name',
                'brand_name',
                'gtin',
            )
        }),
        ('ATC Classification', {
            'fields': (
                'atc_code',
                'atc_level1',
                'atc_level2',
                'atc_level3',
                'atc_level4',
                'atc_level5',
            )
        }),
        ('UK Classification', {
            'fields': (
                'uk_classification',
                'controlled_substance',
                'controlled_schedule',
            )
        }),
        ('Dosage & Form', {
            'fields': (
                'dosage_form',
                'strength',
                'unit_of_measure',
                'active_ingredients',
                'excipients',
            )
        }),
        ('Clinical Information', {
            'fields': (
                'indications',
                'contraindications',
                'warnings',
                'side_effects',
                'interactions',
                'dosage_instructions',
            ),
            'classes': ('collapse',)
        }),
        ('Prescription Requirements', {
            'fields': (
                'requires_prescription',
                'requires_pharmacist_consultation',
                'requires_identity_verification',
                'max_quantity_per_order',
                'max_quantity_per_month',
            )
        }),
        ('Storage & Handling', {
            'fields': (
                'storage_conditions',
                'requires_refrigeration',
                'shelf_life_months',
            ),
            'classes': ('collapse',)
        }),
        ('Regulatory', {
            'fields': (
                'ema_authorization',
                'marketing_authorization_holder',
                'approval_date',
                'is_active',
                'withdrawal_date',
                'withdrawal_reason',
            )
        }),
        ('Resources', {
            'fields': (
                'image_url',
                'package_leaflet_url',
                'spc_url',
                'search_keywords',
            ),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at',
                'created_by',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = ['activate_medicines', 'deactivate_medicines', 'mark_as_controlled']

    def classification_badge(self, obj):
        colors = {
            'POM': 'red',
            'P': 'orange',
            'GSL': 'green',
        }
        color = colors.get(obj.uk_classification, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.uk_classification
        )
    classification_badge.short_description = 'Classification'

    def controlled_badge(self, obj):
        if obj.controlled_substance:
            return format_html(
                '<span style="color: red; font-weight: bold;">⚠ CONTROLLED ({})</span>',
                obj.controlled_schedule or 'Unknown'
            )
        return '-'
    controlled_badge.short_description = 'Controlled'

    def activate_medicines(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} medicines activated.')
    activate_medicines.short_description = 'Activate selected medicines'

    def deactivate_medicines(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} medicines deactivated.')
    deactivate_medicines.short_description = 'Deactivate selected medicines'

    def mark_as_controlled(self, request, queryset):
        updated = queryset.update(controlled_substance=True)
        self.message_user(request, f'{updated} medicines marked as controlled.')
    mark_as_controlled.short_description = 'Mark as controlled substance'


@admin.register(MedicineInteraction)
class MedicineInteractionAdmin(admin.ModelAdmin):
    """Admin interface for medicine interactions"""

    list_display = [
        'medicine_a',
        'medicine_b',
        'interaction_type',
        'created_at',
    ]

    list_filter = [
        'interaction_type',
    ]

    search_fields = [
        'medicine_a__name',
        'medicine_b__name',
        'description',
    ]

    readonly_fields = ['created_at']
