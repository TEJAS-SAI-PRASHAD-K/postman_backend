"""
Route optimization endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.route_service import RouteService
from app.schemas.route import OptimizedRouteResponse, RouteOptimizationRequest
from app.api.deps import get_current_postman, verify_postman_owns_resource
from app.models.postman import Postman

router = APIRouter(prefix="/route", tags=["Route Optimization"])


@router.get("/optimize/{postman_id}", response_model=OptimizedRouteResponse)
async def get_optimized_route(
    postman_id: str,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Get optimized delivery route for postman.
    
    Uses Nearest Neighbor algorithm to optimize delivery sequence.
    Customer-provided location pins are preferred over geocoded addresses.
    """
    verify_postman_owns_resource(postman_id, current_postman)
    
    route_service = RouteService(db)
    return route_service.optimize_route(postman_id)


@router.post("/optimize/{postman_id}", response_model=OptimizedRouteResponse)
async def optimize_route_with_options(
    postman_id: str,
    request: RouteOptimizationRequest,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Get optimized route with custom options.
    
    - Can specify current location as starting point
    - Can include/exclude delivered or failed parcels
    """
    verify_postman_owns_resource(postman_id, current_postman)
    
    route_service = RouteService(db)
    return route_service.optimize_route(postman_id, request)
