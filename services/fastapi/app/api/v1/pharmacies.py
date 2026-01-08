"""
Pharmacies API Routes - GPS-aware search
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID

from ...database import get_db
from ...schemas import PharmacySearchRequest, PharmacySearchResult
from ...services.geospatial import GeospatialService

router = APIRouter()


@router.get("/nearby", response_model=List[PharmacySearchResult])
async def search_nearby_pharmacies(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lng: float = Query(..., ge=-180, le=180, description="Longitude"),
    radius: float = Query(10.0, ge=1, le=50, description="Search radius in km"),
    medicines: Optional[str] = Query(None, description="Comma-separated medicine IDs"),
    db: AsyncSession = Depends(get_db)
):
    """
    Find nearby pharmacies with optional stock availability check.

    Smart Routing Algorithm:
    - Searches within specified radius
    - If medicine IDs provided, checks stock availability
    - Returns composite score: 60% availability + 40% proximity
    - Results sorted by composite score (best match first)

    Args:
        lat: Customer latitude
        lng: Customer longitude
        radius: Search radius in kilometers (1-50)
        medicines: Optional comma-separated list of medicine UUIDs

    Returns:
        List of pharmacies with distance, availability, and composite scores
    """

    # Parse medicine IDs if provided
    medicine_ids = None
    if medicines:
        try:
            medicine_ids = [UUID(mid.strip()) for mid in medicines.split(",")]
        except ValueError:
            medicine_ids = None

    # Use geospatial service
    geo_service = GeospatialService(db)
    results = await geo_service.find_nearby_pharmacies_with_stock(
        latitude=lat,
        longitude=lng,
        medicine_ids=medicine_ids,
        radius_km=radius
    )

    return results


@router.get("/{tenant_id}/info")
async def get_pharmacy_info(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed information about a specific pharmacy.

    Returns:
        Pharmacy details including location, opening hours, services
    """
    # TODO: Implement pharmacy detail retrieval
    return {
        "message": "Pharmacy info endpoint",
        "tenant_id": str(tenant_id)
    }


@router.get("/{tenant_id}/inventory/search")
async def search_pharmacy_inventory(
    tenant_id: UUID,
    q: str = Query(..., min_length=2, description="Search query"),
    db: AsyncSession = Depends(get_db)
):
    """
    Search medicines in a specific pharmacy's inventory.

    Args:
        tenant_id: Pharmacy UUID
        q: Search query (medicine name)

    Returns:
        List of available medicines with stock levels and prices
    """
    # TODO: Implement inventory search
    return {
        "message": "Inventory search endpoint",
        "tenant_id": str(tenant_id),
        "query": q,
        "results": []
    }
