"""
CRUD (Create, Read, Update, Delete) database operations.
"""
from sqlalchemy.orm import Session
from sqlalchemy import String, JSON
from typing import Any # <-- NEW: Import 'Any' for type hinting
from . import models, schemas
from .constants import PerformanceTier

# A mapping of component type strings to their SQLAlchemy models
COMPONENT_MODELS = {
    "cpus": models.CPU,
    "motherboards": models.Motherboard,
    "gpus": models.GPU,
    "rams": models.RAM,
    "psus": models.PSU,
    "cases": models.Case,
    "cpu_coolers": models.CPUCooler,
    "storage": models.Storage,
}

def get_component_by_id(db: Session, component_type: str, component_id: str):
    """Fetches a single component by its ID."""
    if component_type not in COMPONENT_MODELS:
        return None
    model = COMPONENT_MODELS[component_type]
    return db.query(model).filter(model.id == component_id).first()

def get_components(db: Session, component_type: str, filters: dict, limit: int = 100):
    """
    Fetches a list of components, applying dynamic filters.
    """
    if component_type not in COMPONENT_MODELS:
        return []

    model = COMPONENT_MODELS[component_type]
    query = db.query(model)
    
    # Handle pagination
    try:
        page = int(filters.pop("page", 1))
    except ValueError:
        page = 1
    page = max(page, 1)
    page_offset = (page - 1) * limit

    # Apply dynamic filters
    for key, value in filters.items():
        if hasattr(model, key):
            column = getattr(model, key)
            
            # For simple types
            if isinstance(column.type, (String, models.Integer, models.Float, models.Boolean)):
                query = query.filter(column == value)
            
            # For JSON list types (like socket_support)
            elif isinstance(column.type, JSON):
                # Use LIKE to query inside the JSON string.
                # This works on SQLite, unlike .contains()
                query = query.filter(column.cast(String).like(f'%"{value}"%'))
            
    return query.offset(page_offset).limit(limit).all()


def get_upgrade_recommendations(
    db: Session, component_type: str, base_component: Any # <-- MODIFIED: Was models.Base
) -> list:
    """
    Gets upgrade recommendations based on price and tier.
    """
    if component_type not in COMPONENT_MODELS:
        return []
        
    model = COMPONENT_MODELS[component_type]
    
    # 1. Find the base component's tier
    base_tier = getattr(base_component, 'tier', PerformanceTier.MID_RANGE)
    
    # 2. Determine target tiers
    if base_tier == PerformanceTier.ENTRY:
        target_tiers = [PerformanceTier.MID_RANGE]
    elif base_tier == PerformanceTier.MID_RANGE:
        target_tiers = [PerformanceTier.HIGH_END]
    elif base_tier == PerformanceTier.HIGH_END:
        target_tiers = [PerformanceTier.ULTRA]
    else:
        return [] # Can't upgrade from Ultra

    # 3. Find components in the target tier, slightly more expensive
    base_price = base_component.price
    
    query = db.query(model).filter(
        model.tier.in_(target_tiers),
        model.price > base_price,
        model.price <= base_price * 1.8 # Up to 80% more expensive
    ).order_by(model.price.asc()).limit(5)
    
    return query.all()