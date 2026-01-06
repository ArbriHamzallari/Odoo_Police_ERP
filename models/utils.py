# -*- coding: utf-8 -*-

import math


def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points on Earth
    using the Haversine formula. Returns distance in kilometers.
    
    Args:
        lat1, lon1: Latitude and longitude of first point (in decimal degrees)
        lat2, lon2: Latitude and longitude of second point (in decimal degrees)
    
    Returns:
        Distance in kilometers (float). Returns 0.0 if coordinates are invalid.
    """
    # Check if all coordinates are provided and valid
    try:
        # Convert to float and check for None/empty values
        lat1 = float(lat1) if lat1 is not None else None
        lon1 = float(lon1) if lon1 is not None else None
        lat2 = float(lat2) if lat2 is not None else None
        lon2 = float(lon2) if lon2 is not None else None
        
        if not all([lat1 is not None, lon1 is not None, lat2 is not None, lon2 is not None]):
            return 0.0
        
        # Validate coordinate ranges
        if not (-90 <= lat1 <= 90) or not (-90 <= lat2 <= 90):
            return 0.0
        if not (-180 <= lon1 <= 180) or not (-180 <= lon2 <= 180):
            return 0.0
        
    except (ValueError, TypeError):
        return 0.0
    
    # Radius of Earth in kilometers
    R = 6371.0
    
    # Convert degrees to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    # Differences
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    # Haversine formula
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    distance = R * c
    
    # Ensure result is finite and non-negative
    if not math.isfinite(distance) or distance < 0:
        return 0.0
    
    return distance

