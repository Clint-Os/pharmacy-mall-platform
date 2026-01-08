"""
Orders API Routes
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_db
from ...dependencies import get_current_user, require_tenant
from ...models import User, Tenant
from ...schemas import OrderCreate, OrderDetail, SuccessResponse

router = APIRouter()


@router.post("", response_model=OrderDetail)
async def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new order.

    Validates:
    - Medicine availability in pharmacy inventory
    - Prescription requirement (if needed)
    - Stock levels

    Returns:
        Created order with order number and details
    """
    # TODO: Implement order creation logic
    return {"message": "Order creation endpoint"}


@router.get("/{order_id}", response_model=OrderDetail)
async def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get order details.

    Returns:
        Order information including items, status, delivery info
    """
    # TODO: Implement order retrieval
    return {"message": "Get order endpoint"}


@router.patch("/{order_id}/status", response_model=SuccessResponse)
async def update_order_status(
    order_id: str,
    status: str,
    tenant: Tenant = Depends(require_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Update order status (pharmacy staff only).

    Allowed status transitions:
    - PAID → PREPARING
    - PREPARING → READY_FOR_PICKUP / OUT_FOR_DELIVERY
    - OUT_FOR_DELIVERY → DELIVERED
    """
    # TODO: Implement status update
    return SuccessResponse(message="Order status updated")
