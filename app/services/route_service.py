"""
Route optimization service using Nearest Neighbor algorithm.
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from fastapi import HTTPException, status
from datetime import datetime, date
from typing import List, Tuple, Optional
import math

from app.models.parcel import Parcel, DeliveryStatus
from app.models.postman import Postman
from app.schemas.route import OptimizedRouteResponse, RoutePoint, RouteOptimizationRequest


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two points in meters using Haversine formula."""
    R = 6371000  # Earth's radius in meters
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)
    
    a = (math.sin(delta_lat / 2) ** 2 +
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


class RouteService:
    """Handle route optimization."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def optimize_route(
        self,
        postman_id: str,
        request: RouteOptimizationRequest = None
    ) -> OptimizedRouteResponse:
        """Optimize delivery route using Nearest Neighbor algorithm."""
        if request is None:
            request = RouteOptimizationRequest()
        
        # Get postman for starting location
        postman = self.db.query(Postman).filter(Postman.id == postman_id).first()
        if not postman:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Postman not found"
            )
        
        # Build filter conditions
        conditions = [Parcel.postman_id == postman_id]
        
        if request.exclude_delivered:
            conditions.append(Parcel.status != DeliveryStatus.DELIVERED)
        if request.exclude_failed:
            conditions.append(Parcel.status != DeliveryStatus.FAILED)
        
        # Get parcels to optimize
        parcels = self.db.query(Parcel).filter(and_(*conditions)).all()
        
        if not parcels:
            # Return empty route
            start_lat = request.current_lat or (float(postman.last_known_lat) if postman.last_known_lat else 0)
            start_lng = request.current_lng or (float(postman.last_known_lng) if postman.last_known_lng else 0)
            
            return OptimizedRouteResponse(
                postman_id=postman_id,
                generated_at=datetime.utcnow(),
                total_parcels=0,
                algorithm_used="nearest_neighbor",
                start_lat=start_lat,
                start_lng=start_lng,
                route=[],
                total_distance_meters=0,
                total_time_seconds=0
            )
        
        # Determine starting point
        if request.current_lat and request.current_lng:
            start_lat, start_lng = request.current_lat, request.current_lng
        elif postman.last_known_lat and postman.last_known_lng:
            start_lat = float(postman.last_known_lat)
            start_lng = float(postman.last_known_lng)
        else:
            # Use first parcel location as fallback
            loc = parcels[0].get_delivery_location()
            start_lat, start_lng = loc if loc[0] else (0, 0)
        
        # Filter parcels with valid locations
        parcels_with_locations = []
        for p in parcels:
            loc = p.get_delivery_location()
            if loc[0] is not None and loc[1] is not None:
                parcels_with_locations.append((p, loc[0], loc[1], p.has_customer_pin))
        
        if not parcels_with_locations:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No parcels with valid locations to optimize"
            )
        
        # Nearest Neighbor algorithm
        optimized_route = self._nearest_neighbor(
            start_lat, start_lng, parcels_with_locations
        )
        
        # Build response
        route_points = []
        total_distance = 0
        prev_lat, prev_lng = start_lat, start_lng
        
        for i, (parcel, lat, lng, is_customer_pin) in enumerate(optimized_route):
            distance = int(haversine_distance(prev_lat, prev_lng, lat, lng))
            total_distance += distance
            
            # Rough time estimate: 30 km/h average speed + 3 min per delivery
            time_seconds = int(distance / 8.33) + 180  # 30 km/h = 8.33 m/s
            
            route_points.append(RoutePoint(
                sequence=i + 1,
                parcel_id=parcel.id,
                tracking_number=parcel.tracking_number,
                recipient_name=parcel.recipient_name,
                recipient_address=parcel.recipient_address,
                lat=lat,
                lng=lng,
                is_customer_pin=is_customer_pin,
                estimated_distance_meters=distance,
                estimated_time_seconds=time_seconds
            ))
            
            prev_lat, prev_lng = lat, lng
        
        # Update delivery sequence in database
        for i, (parcel, _, _, _) in enumerate(optimized_route):
            parcel.delivery_sequence = i + 1
        self.db.commit()
        
        # Total time estimate
        total_time = sum(p.estimated_time_seconds or 0 for p in route_points)
        
        return OptimizedRouteResponse(
            postman_id=postman_id,
            generated_at=datetime.utcnow(),
            total_parcels=len(route_points),
            algorithm_used="nearest_neighbor",
            start_lat=start_lat,
            start_lng=start_lng,
            route=route_points,
            total_distance_meters=total_distance,
            total_time_seconds=total_time
        )
    
    def _nearest_neighbor(
        self,
        start_lat: float,
        start_lng: float,
        parcels: List[Tuple[Parcel, float, float, bool]]
    ) -> List[Tuple[Parcel, float, float, bool]]:
        """Nearest Neighbor TSP approximation algorithm."""
        if not parcels:
            return []
        
        remaining = list(parcels)
        result = []
        current_lat, current_lng = start_lat, start_lng
        
        while remaining:
            # Find nearest parcel
            nearest_idx = 0
            nearest_distance = float('inf')
            
            for i, (_, lat, lng, _) in enumerate(remaining):
                dist = haversine_distance(current_lat, current_lng, lat, lng)
                if dist < nearest_distance:
                    nearest_distance = dist
                    nearest_idx = i
            
            # Add to result and update current position
            nearest = remaining.pop(nearest_idx)
            result.append(nearest)
            current_lat, current_lng = nearest[1], nearest[2]
        
        return result
