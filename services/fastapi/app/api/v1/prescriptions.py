"""
Prescriptions API Routes
"""

from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_db
from ...dependencies import get_current_user, require_prescription_approval
from ...models import User, PharmacyStaff
from ...schemas import PrescriptionDetail, PrescriptionVerifyRequest, SuccessResponse

router = APIRouter()


@router.post("/upload", response_model=PrescriptionDetail)
async def upload_prescription(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload prescription file (customer).

    Accepts: PDF, JPG, JPEG, PNG
    Max size: 10 MB

    Triggers:
    - File upload to S3/MinIO
    - Optional OCR processing (background task)
    - Notification to pharmacy staff

    Returns:
        Prescription record with upload confirmation
    """
    # TODO: Implement prescription upload
    return {"message": "Prescription upload endpoint"}


@router.get("/{prescription_id}/status", response_model=PrescriptionDetail)
async def get_prescription_status(
    prescription_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get prescription verification status.

    Returns:
        Prescription details and current status
    """
    # TODO: Implement status check
    return {"message": "Prescription status endpoint"}


@router.post("/{prescription_id}/verify", response_model=SuccessResponse)
async def verify_prescription(
    prescription_id: str,
    verification: PrescriptionVerifyRequest,
    staff: PharmacyStaff = Depends(require_prescription_approval),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify prescription (pharmacist only).

    Requires: can_approve_prescriptions permission

    Updates prescription status to VERIFIED or REJECTED.
    """
    # TODO: Implement verification logic
    return SuccessResponse(message="Prescription verified")
