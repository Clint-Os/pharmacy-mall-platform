"""
Tenant Management Models

This module contains the core multi-tenancy models for the pharmacy mall platform.
Each pharmacy gets its own tenant with isolated data and permissions.
"""

import uuid
from django.contrib.gis.db import models as gis_models
from django.contrib.gis.geos import Point
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.utils import timezone
from django.db.models import Q


class ComplianceStatus(models.TextChoices):
    """Compliance status for pharmacy tenants"""
    PENDING = 'PENDING', 'Pending Review'
    ACTIVE = 'ACTIVE', 'Active - Compliant'
    SUSPENDED = 'SUSPENDED', 'Suspended'
    UNDER_REVIEW = 'UNDER_REVIEW', 'Under Compliance Review'
    NON_COMPLIANT = 'NON_COMPLIANT', 'Non-Compliant'


class SubscriptionTier(models.TextChoices):
    """Subscription tiers for pharmacy tenants"""
    FREE = 'FREE', 'Free Trial'
    BASIC = 'BASIC', 'Basic Plan'
    PROFESSIONAL = 'PROFESSIONAL', 'Professional Plan'
    ENTERPRISE = 'ENTERPRISE', 'Enterprise Plan'


class Tenant(gis_models.Model):
    """
    Pharmacy tenant - each pharmacy gets its own isolated e-premise.

    Multi-tenancy Strategy:
    - Shared table with tenant_id for common data (orders, prescriptions)
    - Separate schema for sensitive data (inventory, pricing, staff)
    - Row-Level Security enforces isolation at database level
    """

    # Primary Key
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the tenant"
    )

    # Schema Management
    schema_name = models.CharField(
        max_length=63,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[a-z][a-z0-9_]*$',
                message='Schema name must start with a letter and contain only lowercase letters, numbers, and underscores'
            )
        ],
        help_text="PostgreSQL schema name for tenant-specific data"
    )

    # Basic Information
    name = models.CharField(
        max_length=255,
        help_text="Pharmacy name (e.g., 'Green Valley Pharmacy')"
    )

    legal_entity = models.CharField(
        max_length=255,
        help_text="Legal business name"
    )

    # License & Compliance
    license_number = models.CharField(
        max_length=100,
        unique=True,
        help_text="Pharmacy license number issued by regulatory authority"
    )

    license_verified = models.BooleanField(
        default=False,
        help_text="Whether license has been verified with EMA/national registry"
    )

    license_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of license verification"
    )

    license_expiry_date = models.DateField(
        null=True,
        blank=True,
        help_text="License expiration date"
    )

    ema_registration = models.CharField(
        max_length=100,
        blank=True,
        help_text="EMA registration number (if applicable)"
    )

    # Geospatial Location (PostGIS)
    location = gis_models.PointField(
        geography=True,
        srid=4326,  # WGS 84
        help_text="Pharmacy location (lat/lng for GPS routing)"
    )

    address = models.JSONField(
        help_text="Structured address: {street, city, postal_code, country, etc.}"
    )

    service_radius_km = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        help_text="Service radius in kilometers for delivery"
    )

    # Contact Information
    phone_number = models.CharField(
        max_length=20,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message='Phone number must be entered in format: +999999999. Up to 15 digits allowed.'
            )
        ]
    )

    email = models.EmailField(
        help_text="Primary contact email for the pharmacy"
    )

    website = models.URLField(
        blank=True,
        help_text="Pharmacy website (optional)"
    )

    # Business Details
    opening_hours = models.JSONField(
        default=dict,
        help_text="Operating hours: {monday: {open: '09:00', close: '18:00'}, ...}"
    )

    services_offered = models.JSONField(
        default=list,
        help_text="List of services: ['prescription_dispensing', 'otc_sales', 'vaccination', etc.]"
    )

    # Compliance
    compliance_status = models.CharField(
        max_length=20,
        choices=ComplianceStatus.choices,
        default=ComplianceStatus.PENDING,
        help_text="Current compliance status"
    )

    gdpr_data_officer = models.EmailField(
        help_text="GDPR Data Protection Officer email"
    )

    last_audit_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last compliance audit date"
    )

    next_audit_due = models.DateField(
        null=True,
        blank=True,
        help_text="Next scheduled audit date"
    )

    # Business Settings
    onboarded_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Tenant onboarding timestamp"
    )

    activated_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When tenant was activated (license verified)"
    )

    is_active = models.BooleanField(
        default=True,
        help_text="Whether tenant is currently active"
    )

    subscription_tier = models.CharField(
        max_length=20,
        choices=SubscriptionTier.choices,
        default=SubscriptionTier.FREE,
        help_text="Current subscription plan"
    )

    subscription_expiry = models.DateField(
        null=True,
        blank=True,
        help_text="Subscription expiration date"
    )

    # Settings
    settings = models.JSONField(
        default=dict,
        help_text="Tenant-specific settings: {notifications: {}, theme: {}, etc.}"
    )

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tenants'
        verbose_name = 'Pharmacy Tenant'
        verbose_name_plural = 'Pharmacy Tenants'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['license_number']),
            models.Index(fields=['compliance_status']),
            models.Index(fields=['is_active']),
            gis_models.Index(fields=['location']),  # GiST index for spatial queries
        ]

    def __str__(self):
        return f"{self.name} ({self.license_number})"

    def activate(self):
        """Activate tenant after license verification"""
        self.is_active = True
        self.activated_at = timezone.now()
        self.compliance_status = ComplianceStatus.ACTIVE
        self.save(update_fields=['is_active', 'activated_at', 'compliance_status', 'updated_at'])

    def suspend(self, reason=None):
        """Suspend tenant for compliance issues"""
        self.is_active = False
        self.compliance_status = ComplianceStatus.SUSPENDED
        self.save(update_fields=['is_active', 'compliance_status', 'updated_at'])

        # Log suspension in audit trail
        from compliance.models import AuditLog
        AuditLog.objects.create(
            tenant=self,
            action='TENANT_SUSPENDED',
            resource_type='tenant',
            resource_id=self.id,
            metadata={'reason': reason} if reason else {}
        )

    def is_license_expired(self):
        """Check if pharmacy license has expired"""
        if self.license_expiry_date:
            return self.license_expiry_date < timezone.now().date()
        return False

    def distance_to(self, latitude, longitude):
        """
        Calculate distance to given coordinates in kilometers.
        Uses PostGIS distance calculation.
        """
        from django.contrib.gis.geos import Point
        from django.contrib.gis.db.models.functions import Distance

        point = Point(longitude, latitude, srid=4326)
        distance = Tenant.objects.annotate(
            distance=Distance('location', point)
        ).get(pk=self.pk).distance

        return distance.km if distance else None


class StaffRole(models.TextChoices):
    """Roles for pharmacy staff members"""
    PHARMACIST = 'PHARMACIST', 'Pharmacist'
    PHARMACY_TECHNICIAN = 'PHARMACY_TECHNICIAN', 'Pharmacy Technician'
    MANAGER = 'MANAGER', 'Pharmacy Manager'
    CASHIER = 'CASHIER', 'Cashier'
    DELIVERY_DRIVER = 'DELIVERY_DRIVER', 'Delivery Driver'


class PharmacyStaff(models.Model):
    """
    Staff members working at pharmacy tenants.
    Implements Role-Based Access Control (RBAC) for different permissions.
    """

    # Primary Key
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # Relationships
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='staff_members',
        help_text="Pharmacy tenant this staff member belongs to"
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='pharmacy_roles',
        help_text="Django user account"
    )

    # Role & Permissions
    role = models.CharField(
        max_length=30,
        choices=StaffRole.choices,
        help_text="Staff role determining permissions"
    )

    # Pharmacist-specific fields
    pharmacist_license = models.CharField(
        max_length=100,
        blank=True,
        help_text="Pharmacist license number (required for PHARMACIST role)"
    )

    pharmacist_license_country = models.CharField(
        max_length=2,
        blank=True,
        help_text="ISO 3166-1 alpha-2 country code of license issuing authority"
    )

    license_expiry = models.DateField(
        null=True,
        blank=True,
        help_text="License expiration date"
    )

    license_verified = models.BooleanField(
        default=False,
        help_text="Whether pharmacist license has been verified"
    )

    license_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of license verification"
    )

    # Permissions (RBAC)
    can_approve_prescriptions = models.BooleanField(
        default=False,
        help_text="Can verify and approve prescription uploads"
    )

    can_manage_inventory = models.BooleanField(
        default=False,
        help_text="Can add/edit/delete inventory items"
    )

    can_process_orders = models.BooleanField(
        default=True,
        help_text="Can mark orders as prepared/delivered"
    )

    can_manage_staff = models.BooleanField(
        default=False,
        help_text="Can add/remove staff members"
    )

    can_view_reports = models.BooleanField(
        default=False,
        help_text="Can view analytics and reports"
    )

    # Employment Details
    employment_type = models.CharField(
        max_length=20,
        choices=[
            ('FULL_TIME', 'Full-time'),
            ('PART_TIME', 'Part-time'),
            ('CONTRACT', 'Contract'),
            ('TEMPORARY', 'Temporary'),
        ],
        default='FULL_TIME'
    )

    hire_date = models.DateField(
        default=timezone.now,
        help_text="Employment start date"
    )

    termination_date = models.DateField(
        null=True,
        blank=True,
        help_text="Employment end date (if applicable)"
    )

    is_active = models.BooleanField(
        default=True,
        help_text="Whether staff member is currently active"
    )

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'pharmacy_staff'
        verbose_name = 'Pharmacy Staff Member'
        verbose_name_plural = 'Pharmacy Staff Members'
        unique_together = [['tenant', 'user']]
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'is_active']),
            models.Index(fields=['role']),
            models.Index(fields=['pharmacist_license']),
        ]

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.get_role_display()} at {self.tenant.name}"

    def clean(self):
        """Validation logic"""
        from django.core.exceptions import ValidationError

        # Pharmacists must have license number
        if self.role == StaffRole.PHARMACIST and not self.pharmacist_license:
            raise ValidationError({
                'pharmacist_license': 'Pharmacist license number is required for PHARMACIST role'
            })

        # Check license expiry
        if self.license_expiry and self.license_expiry < timezone.now().date():
            raise ValidationError({
                'license_expiry': 'License has expired'
            })

    def save(self, *args, **kwargs):
        """Auto-assign permissions based on role"""
        if not self.pk:  # New instance
            # Auto-assign permissions based on role
            if self.role == StaffRole.PHARMACIST:
                self.can_approve_prescriptions = True
                self.can_manage_inventory = True
                self.can_process_orders = True
                self.can_view_reports = True
            elif self.role == StaffRole.MANAGER:
                self.can_manage_inventory = True
                self.can_process_orders = True
                self.can_manage_staff = True
                self.can_view_reports = True
            elif self.role == StaffRole.PHARMACY_TECHNICIAN:
                self.can_manage_inventory = True
                self.can_process_orders = True
            elif self.role == StaffRole.CASHIER:
                self.can_process_orders = True
            # DELIVERY_DRIVER has default permissions

        super().save(*args, **kwargs)

    def verify_license(self):
        """Mark pharmacist license as verified"""
        self.license_verified = True
        self.license_verified_at = timezone.now()
        self.save(update_fields=['license_verified', 'license_verified_at', 'updated_at'])

        # Create audit log
        from compliance.models import AuditLog
        AuditLog.objects.create(
            tenant=self.tenant,
            user=self.user,
            action='PHARMACIST_LICENSE_VERIFIED',
            resource_type='pharmacy_staff',
            resource_id=self.id,
            metadata={
                'license_number': self.pharmacist_license,
                'country': self.pharmacist_license_country
            }
        )

    def is_license_expired(self):
        """Check if pharmacist license has expired"""
        if self.license_expiry:
            return self.license_expiry < timezone.now().date()
        return False

    def deactivate(self, termination_date=None):
        """Deactivate staff member"""
        self.is_active = False
        self.termination_date = termination_date or timezone.now().date()
        self.save(update_fields=['is_active', 'termination_date', 'updated_at'])


class TenantDomain(models.Model):
    """
    Custom domains for tenants (optional feature for enterprise customers).
    Example: greenvalley.pharmamall.com → Green Valley Pharmacy
    """

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='domains'
    )

    domain = models.CharField(
        max_length=253,
        unique=True,
        help_text="Custom domain for tenant"
    )

    is_primary = models.BooleanField(
        default=False,
        help_text="Primary domain for tenant"
    )

    is_verified = models.BooleanField(
        default=False,
        help_text="DNS verification status"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tenant_domains'
        verbose_name = 'Tenant Domain'
        verbose_name_plural = 'Tenant Domains'
        ordering = ['-is_primary', 'domain']

    def __str__(self):
        return f"{self.domain} → {self.tenant.name}"
