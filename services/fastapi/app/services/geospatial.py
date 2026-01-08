"""
Geospatial Service - GPS-Aware Routing

Critical service implementing:
- PostGIS proximity queries
- Composite scoring (60% stock availability + 40% distance)
- Redis caching for performance
- Smart routing with inventory awareness
"""

import logging
from typing import List, Optional, Dict
from uuid import UUID
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_DWithin, ST_Distance, ST_GeogFromText
from redis.asyncio import Redis
import json

from ..models import Tenant, Medicine
from ..config import settings

logger = logging.getLogger(__name__)


class GeospatialService:
    """Service for GPS-aware pharmacy search and routing"""

    def __init__(self, db: AsyncSession, redis: Optional[Redis] = None):
        self.db = db
        self.redis = redis

    async def find_nearby_pharmacies_with_stock(
        self,
        latitude: float,
        longitude: float,
        medicine_ids: Optional[List[UUID]] = None,
        radius_km: float = 10.0,
    ) -> List[Dict]:
        """
        Find nearby pharmacies considering both proximity and stock availability.

        Implements smart routing algorithm:
        - Composite score = (60% availability) + (40% proximity)
        - Returns top 20 results sorted by composite score

        Args:
            latitude: Customer latitude
            longitude: Customer longitude
            medicine_ids: List of medicine IDs to check stock for
            radius_km: Search radius in kilometers

        Returns:
            List of pharmacy results with scores and stock info
        """

        # Check cache first
        cache_key = self._get_cache_key(latitude, longitude, radius_km, medicine_ids)
        if self.redis:
            cached = await self._get_from_cache(cache_key)
            if cached:
                logger.info(f"Cache hit for geo query: {cache_key}")
                return cached

        # Create PostGIS point from coordinates
        point = f"SRID=4326;POINT({longitude} {latitude})"

        # Query 1: Find nearby pharmacies (within radius)
        nearby_pharmacies_query = select(
            Tenant,
            func.ST_Distance(
                Tenant.location,
                func.ST_GeogFromText(point)
            ).label("distance_meters")
        ).where(
            and_(
                Tenant.is_active == True,
                func.ST_DWithin(
                    Tenant.location,
                    func.ST_GeogFromText(point),
                    radius_km * 1000  # Convert km to meters
                )
            )
        ).order_by(
            "distance_meters"
        ).limit(20)

        result = await self.db.execute(nearby_pharmacies_query)
        nearby_pharmacies = result.all()

        if not nearby_pharmacies:
            return []

        # If no medicines specified, return pharmacies sorted by distance
        if not medicine_ids or len(medicine_ids) == 0:
            return [
                {
                    "tenant": self._serialize_tenant(tenant),
                    "distance_km": round(distance_meters / 1000, 2),
                    "availability_score": 1.0,
                    "composite_score": 1.0,
                    "available_medicines": {},
                    "missing_medicines": [],
                }
                for tenant, distance_meters in nearby_pharmacies
            ]

        # Query 2: Check stock availability for each pharmacy
        pharmacy_scores = []

        for tenant, distance_meters in nearby_pharmacies:
            # Check stock for this tenant
            stock_info = await self._check_tenant_stock(tenant, medicine_ids)

            # Calculate scores
            distance_km = distance_meters / 1000
            availability_score = len(stock_info["available"]) / len(medicine_ids)
            distance_score = 1 - (distance_km / radius_km)

            # Composite score: 60% availability, 40% proximity
            composite_score = (availability_score * 0.6) + (distance_score * 0.4)

            pharmacy_scores.append({
                "tenant": self._serialize_tenant(tenant),
                "distance_km": round(distance_km, 2),
                "availability_score": round(availability_score, 2),
                "distance_score": round(distance_score, 2),
                "composite_score": round(composite_score, 2),
                "available_medicines": stock_info["available"],
                "missing_medicines": stock_info["missing"],
            })

        # Sort by composite score (descending)
        pharmacy_scores.sort(key=lambda x: x["composite_score"], reverse=True)

        # Cache results
        if self.redis:
            await self._set_cache(cache_key, pharmacy_scores)

        return pharmacy_scores

    async def _check_tenant_stock(
        self,
        tenant: Tenant,
        medicine_ids: List[UUID]
    ) -> Dict:
        """
        Check stock availability for given medicines at a tenant's inventory.

        This queries the tenant-specific schema.

        Returns:
            Dict with "available" (medicine_id -> quantity) and "missing" lists
        """

        # Switch to tenant schema
        await self.db.execute(
            f"SET search_path TO {tenant.schema_name}, public"
        )

        try:
            # Query tenant's inventory
            # Note: This assumes pharmacy_inventory table exists in tenant schema
            inventory_query = f"""
                SELECT medicine_id, quantity_in_stock
                FROM {tenant.schema_name}.pharmacy_inventory
                WHERE medicine_id = ANY(:medicine_ids)
                AND quantity_in_stock > 0
                AND is_available = true
            """

            result = await self.db.execute(
                inventory_query,
                {"medicine_ids": [str(mid) for mid in medicine_ids]}
            )
            stock_records = result.fetchall()

            available = {
                UUID(str(row[0])): row[1]
                for row in stock_records
            }

            missing = [
                mid for mid in medicine_ids
                if mid not in available
            ]

            return {
                "available": available,
                "missing": missing
            }

        except Exception as e:
            logger.error(
                f"Error checking stock for tenant {tenant.id}: {str(e)}",
                exc_info=True
            )
            # Return empty stock on error
            return {
                "available": {},
                "missing": medicine_ids
            }

        finally:
            # Reset search_path
            await self.db.execute("SET search_path TO public")

    def _serialize_tenant(self, tenant: Tenant) -> Dict:
        """Convert Tenant model to dict"""
        from geoalchemy2.shape import to_shape

        # Extract lat/lng from PostGIS point
        point = to_shape(tenant.location)

        return {
            "id": str(tenant.id),
            "name": tenant.name,
            "license_number": tenant.license_number,
            "location": {
                "latitude": point.y,
                "longitude": point.x,
            },
            "address": tenant.address,
            "phone_number": tenant.phone_number,
            "email": tenant.email,
            "opening_hours": tenant.opening_hours,
            "service_radius_km": float(tenant.service_radius_km),
            "services_offered": tenant.services_offered,
        }

    def _get_cache_key(
        self,
        lat: float,
        lng: float,
        radius: float,
        medicine_ids: Optional[List[UUID]]
    ) -> str:
        """Generate cache key for geo query"""
        # Round coordinates to reduce cache key variations
        lat_rounded = round(lat, 3)
        lng_rounded = round(lng, 3)

        meds_str = ""
        if medicine_ids:
            # Sort for consistent cache keys
            sorted_ids = sorted(str(mid) for mid in medicine_ids)
            meds_str = "-".join(sorted_ids[:5])  # Limit to first 5 for key length

        return f"geo:{lat_rounded}:{lng_rounded}:{radius}:{meds_str}"

    async def _get_from_cache(self, key: str) -> Optional[List[Dict]]:
        """Get results from Redis cache"""
        try:
            cached_data = await self.redis.get(key)
            if cached_data:
                return json.loads(cached_data)
        except Exception as e:
            logger.warning(f"Cache read error: {str(e)}")

        return None

    async def _set_cache(self, key: str, data: List[Dict]) -> None:
        """Set results in Redis cache"""
        try:
            await self.redis.setex(
                key,
                settings.GEO_CACHE_TTL,
                json.dumps(data, default=str)
            )
        except Exception as e:
            logger.warning(f"Cache write error: {str(e)}")

    async def calculate_distance(
        self,
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float
    ) -> float:
        """
        Calculate distance between two points in kilometers using PostGIS.

        Args:
            lat1, lng1: First point
            lat2, lng2: Second point

        Returns:
            Distance in kilometers
        """

        query = select(
            func.ST_Distance(
                func.ST_GeogFromText(f"SRID=4326;POINT({lng1} {lat1})"),
                func.ST_GeogFromText(f"SRID=4326;POINT({lng2} {lat2})")
            )
        )

        result = await self.db.execute(query)
        distance_meters = result.scalar()

        return distance_meters / 1000 if distance_meters else 0
