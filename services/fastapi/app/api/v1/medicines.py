"""
Medicines API Routes
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from typing import List
from uuid import UUID

from ...database import get_db
from ...models import Medicine
from ...schemas import MedicineDetail

router = APIRouter()


@router.get("/search", response_model=List[MedicineDetail])
async def search_medicines(
    q: str = Query(..., min_length=2, description="Search query"),
    classification: str = Query(None, regex="^(POM|P|GSL)$"),
    limit: int = Query(50, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    Search medicines by name, generic name, or ATC code.

    Args:
        q: Search query (medicine name or ATC code)
        classification: Optional filter by UK classification (POM/P/GSL)
        limit: Maximum results (default 50, max 100)

    Returns:
        List of matching medicines
    """

    query = select(Medicine).where(
        Medicine.is_active == True
    ).where(
        or_(
            Medicine.name.ilike(f"%{q}%"),
            Medicine.generic_name.ilike(f"%{q}%"),
            Medicine.atc_code.ilike(f"%{q}%")
        )
    )

    if classification:
        query = query.where(Medicine.uk_classification == classification)

    query = query.limit(limit)

    result = await db.execute(query)
    medicines = result.scalars().all()

    return medicines


@router.get("/{medicine_id}", response_model=MedicineDetail)
async def get_medicine_detail(
    medicine_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed information about a specific medicine.

    Args:
        medicine_id: Medicine UUID

    Returns:
        Medicine details including indications, contraindications, etc.
    """

    result = await db.execute(
        select(Medicine).where(Medicine.id == medicine_id)
    )
    medicine = result.scalar_one_or_none()

    if not medicine:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medicine not found"
        )

    return medicine
