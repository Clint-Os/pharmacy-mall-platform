"""
Pydantic Schemas for Request/Response Validation
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, validator
from uuid import UUID


# ============================================
# Authentication Schemas
# ============================================

class Token(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: int
    tenant_id: Optional[UUID] = None


class UserLogin(BaseModel):
    """User login request"""
    username: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=8)


class UserRegister(BaseModel):
    """User registration request"""
    username: str = Field(..., min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., max_length=150)
    last_name: str = Field(..., max_length=150)
    phone_number: str = Field(..., pattern=r'^\+?1?\d{9,15}$')


# ============================================
# Tenant/Pharmacy Schemas
# ============================================

class TenantBase(BaseModel):
    """Base tenant schema"""
    name: str
    phone_number: str
    email: EmailStr


class TenantDetail(TenantBase):
    """Detailed tenant information"""
    id: UUID
    license_number: str
    license_verified: bool
    compliance_status: str
    location: Dict[str, float]  # {lat: ..., lng: ...}
    address: Dict[str, Any]
    service_radius_km: float
    opening_hours: Dict[str, Any]
    services_offered: List[str]
    is_active: bool
    distance_km: Optional[float] = None  # For proximity searches

    class Config:
        from_attributes = True


class PharmacySearchRequest(BaseModel):
    """Search for nearby pharmacies"""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(default=10.0, ge=1, le=50)
    medicine_ids: Optional[List[UUID]] = None


class PharmacySearchResult(BaseModel):
    """Result from pharmacy search"""
    tenant: TenantDetail
    distance_km: float
    availability_score: float
    composite_score: float
    available_medicines: Dict[UUID, int]  # medicine_id -> quantity
    missing_medicines: List[UUID]


# ============================================
# Medicine Schemas
# ============================================

class MedicineBase(BaseModel):
    """Base medicine schema"""
    name: str
    generic_name: str
    strength: str
    dosage_form: str


class MedicineDetail(MedicineBase):
    """Detailed medicine information"""
    id: UUID
    brand_name: Optional[str]
    atc_code: str
    uk_classification: str
    controlled_substance: bool
    gtin: str
    active_ingredients: List[Dict[str, str]]
    indications: str
    contraindications: str
    requires_prescription: bool
    requires_pharmacist_consultation: bool
    max_quantity_per_order: Optional[int]
    is_active: bool
    image_url: Optional[str]

    class Config:
        from_attributes = True


class MedicineSearchRequest(BaseModel):
    """Medicine search request"""
    query: str = Field(..., min_length=2)
    classification: Optional[str] = Field(None, pattern="^(POM|P|GSL)$")
    atc_code: Optional[str] = None
    limit: int = Field(default=50, le=100)


# ============================================
# Prescription Schemas
# ============================================

class PrescriptionUploadRequest(BaseModel):
    """Prescription upload request"""
    prescriber_name: str
    prescriber_license: str
    prescriber_contact: str
    issue_date: date
    verification_method: str = "MANUAL_UPLOAD"


class PrescriptionDetail(BaseModel):
    """Prescription details"""
    id: UUID
    tenant_id: UUID
    status: str
    prescriber_name: str
    issue_date: date
    expiry_date: date
    prescription_file: str
    verification_method: str
    verified_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class PrescriptionVerifyRequest(BaseModel):
    """Pharmacist prescription verification"""
    approved: bool
    rejection_reason: Optional[str] = None


# ============================================
# Order Schemas
# ============================================

class OrderItemCreate(BaseModel):
    """Order item creation"""
    medicine_id: UUID
    quantity: int = Field(..., ge=1)


class OrderCreate(BaseModel):
    """Order creation request"""
    tenant_id: UUID
    items: List[OrderItemCreate] = Field(..., min_items=1)
    prescription_id: Optional[UUID] = None
    delivery_method: str = Field(default="PHARMACY_DELIVERY")
    delivery_address: Optional[Dict[str, Any]] = None


class OrderItemDetail(BaseModel):
    """Order item details"""
    medicine_id: UUID
    medicine_name: str
    quantity: int
    unit_price: float
    line_total: float


class OrderDetail(BaseModel):
    """Order details"""
    id: UUID
    order_number: str
    tenant_id: UUID
    status: str
    items: List[OrderItemDetail]
    subtotal: float
    delivery_fee: float
    tax_amount: float
    total_amount: float
    delivery_method: str
    delivery_address: Optional[Dict[str, Any]]
    estimated_delivery_time: Optional[datetime]
    created_at: datetime
    confirmed_at: Optional[datetime]

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    """Update order status"""
    status: str = Field(
        ...,
        pattern="^(PREPARING|READY_FOR_PICKUP|OUT_FOR_DELIVERY|DELIVERED|CANCELLED)$"
    )
    notes: Optional[str] = None


# ============================================
# Offline Sync Schemas
# ============================================

class OfflineOperation(BaseModel):
    """Single offline operation"""
    operation_type: str
    payload: Dict[str, Any]
    client_timestamp: datetime


class OfflineSyncRequest(BaseModel):
    """Batch offline sync request"""
    operations: List[OfflineOperation] = Field(..., max_items=100)


class OfflineSyncResult(BaseModel):
    """Result of offline sync"""
    synced: List[Dict[str, Any]]
    conflicts: List[Dict[str, Any]]
    failed: List[Dict[str, Any]]


class SyncChangesResponse(BaseModel):
    """Changes since last sync"""
    inventory: List[Dict[str, Any]]
    orders: List[OrderDetail]
    server_timestamp: datetime


# ============================================
# Generic Response Schemas
# ============================================

class SuccessResponse(BaseModel):
    """Generic success response"""
    message: str
    data: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Generic error response"""
    error: str
    detail: Optional[str] = None
    status_code: int


class PaginatedResponse(BaseModel):
    """Paginated list response"""
    items: List[Any]
    total: int
    page: int
    page_size: int
    pages: int
