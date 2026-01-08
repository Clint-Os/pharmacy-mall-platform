"""
DRF Serializers for Tenant Management
"""

from rest_framework import serializers
from rest_framework_gis.serializers import GeoFeatureModelSerializer
from django.contrib.auth.models import User
from .models import Tenant, PharmacyStaff, TenantDomain


class TenantSerializer(GeoFeatureModelSerializer):
    """Serializer for Tenant model with geospatial support"""

    distance = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
        required=False,
        help_text="Distance from search point (km)"
    )

    class Meta:
        model = Tenant
        geo_field = 'location'
        fields = [
            'id', 'schema_name', 'name', 'legal_entity',
            'license_number', 'license_verified', 'license_expiry_date',
            'ema_registration', 'location', 'address', 'service_radius_km',
            'phone_number', 'email', 'website', 'opening_hours',
            'services_offered', 'compliance_status', 'subscription_tier',
            'is_active', 'onboarded_at', 'distance'
        ]
        read_only_fields = [
            'id', 'schema_name', 'license_verified', 'compliance_status',
            'onboarded_at', 'distance'
        ]


class PharmacyStaffSerializer(serializers.ModelSerializer):
    """Serializer for PharmacyStaff model"""

    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_full_name = serializers.SerializerMethodField()

    class Meta:
        model = PharmacyStaff
        fields = [
            'id', 'tenant', 'user', 'user_email', 'user_full_name',
            'role', 'pharmacist_license', 'pharmacist_license_country',
            'license_expiry', 'license_verified', 'employment_type',
            'hire_date', 'is_active', 'can_approve_prescriptions',
            'can_manage_inventory', 'can_process_orders', 'can_manage_staff',
            'can_view_reports'
        ]
        read_only_fields = ['id', 'license_verified', 'license_verified_at']

    def get_user_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
