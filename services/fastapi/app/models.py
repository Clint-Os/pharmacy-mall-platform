"""
SQLAlchemy Models for FastAPI

These models mirror the Django models for async database access.
They read from the same PostgreSQL database.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, Column, String, Integer, Float, DateTime, Date, ForeignKey, Text, JSON, DECIMAL
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from .database import Base


class User(Base):
    """User model (mirrors Django auth_user)"""
    __tablename__ = "auth_user"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(150), unique=True, nullable=False, index=True)
    email = Column(String(254), index=True)
    first_name = Column(String(150))
    last_name = Column(String(150))
    password = Column(String(128), nullable=False)
    is_active = Column(Boolean, default=True)
    is_staff = Column(Boolean, default=False)
    is_superuser = Column(Boolean, default=False)
    date_joined = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)


class Tenant(Base):
    """Pharmacy tenant model"""
    __tablename__ = "tenants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    schema_name = Column(String(63), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    legal_entity = Column(String(255), nullable=False)

    # License & Compliance
    license_number = Column(String(100), unique=True, nullable=False, index=True)
    license_verified = Column(Boolean, default=False)
    license_verified_at = Column(DateTime, nullable=True)
    license_expiry_date = Column(Date, nullable=True)
    ema_registration = Column(String(100))

    # Geospatial (PostGIS)
    location = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    address = Column(JSON, nullable=False)
    service_radius_km = Column(DECIMAL(5, 2), default=10.00)

    # Contact
    phone_number = Column(String(20), nullable=False)
    email = Column(String(254), nullable=False)
    website = Column(String(200))

    # Business
    opening_hours = Column(JSON, default=dict)
    services_offered = Column(JSON, default=list)

    # Compliance
    compliance_status = Column(String(20), default="PENDING", index=True)
    gdpr_data_officer = Column(String(254), nullable=False)
    last_audit_date = Column(DateTime, nullable=True)
    next_audit_due = Column(Date, nullable=True)

    # Status
    onboarded_at = Column(DateTime, default=datetime.utcnow)
    activated_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    subscription_tier = Column(String(20), default="FREE")
    subscription_expiry = Column(Date, nullable=True)

    # Settings
    settings = Column(JSON, default=dict)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    staff_members = relationship("PharmacyStaff", back_populates="tenant")


class PharmacyStaff(Base):
    """Pharmacy staff model"""
    __tablename__ = "pharmacy_staff"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("auth_user.id"), nullable=False)

    # Role & Permissions
    role = Column(String(30), nullable=False, index=True)

    # Pharmacist license
    pharmacist_license = Column(String(100))
    pharmacist_license_country = Column(String(2))
    license_expiry = Column(Date, nullable=True)
    license_verified = Column(Boolean, default=False)
    license_verified_at = Column(DateTime, nullable=True)

    # Permissions
    can_approve_prescriptions = Column(Boolean, default=False)
    can_manage_inventory = Column(Boolean, default=False)
    can_process_orders = Column(Boolean, default=True)
    can_manage_staff = Column(Boolean, default=False)
    can_view_reports = Column(Boolean, default=False)

    # Employment
    employment_type = Column(String(20), default="FULL_TIME")
    hire_date = Column(Date, default=datetime.utcnow)
    termination_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, index=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tenant = relationship("Tenant", back_populates="staff_members")
    user = relationship("User")


class Medicine(Base):
    """Medicine catalog model"""
    __tablename__ = "medicines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Basic info
    name = Column(String(255), nullable=False, index=True)
    generic_name = Column(String(255), nullable=False, index=True)
    brand_name = Column(String(255))

    # ATC Classification
    atc_code = Column(String(7), unique=True, nullable=False, index=True)
    atc_level1 = Column(String(1), nullable=False)
    atc_level2 = Column(String(100), nullable=False)
    atc_level3 = Column(String(100))
    atc_level4 = Column(String(100))
    atc_level5 = Column(String(255))

    # UK Classification
    uk_classification = Column(String(3), nullable=False, index=True)

    # Controlled substances
    controlled_substance = Column(Boolean, default=False, index=True)
    controlled_schedule = Column(String(10))

    # Product identification
    gtin = Column(String(14), unique=True, nullable=False, index=True)
    ema_authorization = Column(String(100))
    marketing_authorization_holder = Column(String(255))

    # Dosage & form
    dosage_form = Column(String(20), nullable=False)
    strength = Column(String(100), nullable=False)
    unit_of_measure = Column(String(20), default="unit")
    active_ingredients = Column(JSON, nullable=False)
    excipients = Column(JSON, default=list)

    # Clinical information
    indications = Column(Text, nullable=False)
    contraindications = Column(Text, nullable=False)
    warnings = Column(Text)
    side_effects = Column(Text)
    interactions = Column(Text)
    dosage_instructions = Column(Text)

    # Prescription requirements
    requires_prescription = Column(Boolean, default=False, index=True)
    requires_pharmacist_consultation = Column(Boolean, default=False)
    requires_identity_verification = Column(Boolean, default=False)
    max_quantity_per_order = Column(Integer, nullable=True)
    max_quantity_per_month = Column(Integer, nullable=True)

    # Storage
    storage_conditions = Column(String(255), default="Store in a cool, dry place")
    requires_refrigeration = Column(Boolean, default=False)
    shelf_life_months = Column(Integer, nullable=True)

    # Regulatory status
    is_active = Column(Boolean, default=True, index=True)
    approval_date = Column(Date, nullable=True)
    withdrawal_date = Column(Date, nullable=True)
    withdrawal_reason = Column(Text)

    # Media
    image_url = Column(String(200))
    package_leaflet_url = Column(String(200))
    spc_url = Column(String(200))

    # Search
    search_keywords = Column(Text)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Customer(Base):
    """Customer model"""
    __tablename__ = "customers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("auth_user.id"), unique=True, nullable=False)

    # Identity verification
    identity_verified = Column(Boolean, default=False)
    identity_document_type = Column(String(50))
    identity_document_number = Column(String(100))
    identity_verified_at = Column(DateTime, nullable=True)

    # Contact
    phone_number = Column(String(20), nullable=False)
    phone_verified = Column(Boolean, default=False)

    # Preferences
    default_delivery_address = Column(JSON, nullable=True)

    # GDPR
    marketing_consent = Column(Boolean, default=False)
    data_processing_consent = Column(Boolean, default=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User")


class Order(Base):
    """Order model"""
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True)

    # Order details
    order_number = Column(String(50), unique=True, nullable=False)
    status = Column(String(30), nullable=False, default="CART", index=True)

    # Prescription
    prescription_id = Column(UUID(as_uuid=True), nullable=True)
    requires_prescription = Column(Boolean, default=False)

    # Pricing
    subtotal = Column(DECIMAL(10, 2), nullable=False)
    delivery_fee = Column(DECIMAL(10, 2), default=0)
    tax_amount = Column(DECIMAL(10, 2), default=0)
    total_amount = Column(DECIMAL(10, 2), nullable=False)

    # Delivery
    delivery_method = Column(String(30), default="PHARMACY_DELIVERY")
    delivery_address = Column(JSON, nullable=True)
    estimated_delivery_time = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    confirmed_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)

    # Relationships
    tenant = relationship("Tenant")
    customer = relationship("Customer")


class Prescription(Base):
    """Prescription model"""
    __tablename__ = "prescriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True)

    # Prescriber details
    prescriber_name = Column(String(255), nullable=False)
    prescriber_license = Column(String(100), nullable=False)
    prescriber_contact = Column(String(100), nullable=False)

    # Dates
    issue_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=False)

    # Verification
    verification_method = Column(String(30), nullable=False)
    status = Column(String(30), nullable=False, default="PENDING_UPLOAD", index=True)
    verified_by_id = Column(UUID(as_uuid=True), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text)

    # Storage
    prescription_file = Column(String(500), nullable=False)
    ocr_extracted_text = Column(Text)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tenant = relationship("Tenant")
    customer = relationship("Customer")
