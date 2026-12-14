# expert_validation/review_queue.py

"""
Read-side of the expert-validation subsystem.

This module constructs the expert review queue by finding observations 
associated with active priority events that have not yet received a 
completed expert validation. It orders them by urgency and returns 
JSON-serializable records for the Official Dashboard.

This module does NOT:
- Calculate risk or perform disease classification
- Write validation records or generate advisories
- Create database sessions or commit transactions
- Import ORM models or perform spatial analysis beyond ST_AsGeoJSON
"""

from sqlalchemy import text


def get_review_queue(
    session,
    *,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    """
    Retrieve the expert review queue of unvalidated observations 
    associated with active priority events.

    Args:
        session: Injected SQLAlchemy Session.
        limit: Maximum number of records to return (1 to 100). Default 50.
        offset: Number of records to skip. Default 0.

    Returns:
        List of JSON-serializable dictionaries representing queue items.

    Raises:
        ValueError: If limit is outside [1, 100] or offset is < 0.
        SQLAlchemyError: Propagated from database failures.
    """
    # Input validation
    if limit < 1 or limit > 100:
        raise ValueError(f"limit must be between 1 and 100, got {limit}")
    if offset < 0:
        raise ValueError(f"offset must be >= 0, got {offset}")

    query = text("""
        SELECT DISTINCT
            o.id                            AS observation_id,
            pe.id                           AS priority_event_id,
            o.field_id,
            f.farmer_id,
            f.crop_name                     AS crop_type,
            o.crop                          AS crop,
            o.diagnosis,
            o.confidence,
            o.severity,
            o.image_url,
            o.submitted_at,
            ST_AsGeoJSON(o.location)::jsonb AS location,
            COALESCE(pe.risk_score, 0.0)    AS risk_score,
            pe.spatial_score,
            pe.weather_score,
            pe.confidence_score,
            pe.severity_score,
            pe.case_count,
            pe.radius_km,
            pe.window_days,
            pe.detected_at
        FROM observation o
        JOIN field f
            ON o.field_id = f.id
        LEFT JOIN priority_event pe
            ON pe.observation_id = o.id AND pe.status = 'active'
        WHERE NOT EXISTS (
              SELECT 1
              FROM expert_validation ev
              WHERE ev.observation_id = o.id
                AND ev.decision IN ('confirmed', 'corrected')
          )
        ORDER BY
            risk_score DESC,
            o.submitted_at DESC

        LIMIT :limit
        OFFSET :offset
    """)

    result = session.execute(query, {"limit": limit, "offset": offset})
    
    queue = []
    for row in result.mappings():
        queue.append({
            "observation_id": str(row.observation_id),
            "priority_event_id": str(row.priority_event_id) if row.priority_event_id else None,
            "field_id": str(row.field_id),
            "farmer_id": str(row.farmer_id),
            "crop_type": row.crop_type,
            "crop": row.crop,
            "diagnosis": row.diagnosis,
            "confidence": float(row.confidence) if row.confidence is not None else None,
            "severity": row.severity,
            "image_url": row.image_url,
            "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
            "location": row.location,  # Already a dict from ST_AsGeoJSON()::json
            "risk_score": float(row.risk_score) if row.risk_score is not None else 0.0,
            "spatial_score": float(row.spatial_score) if row.spatial_score is not None else None,
            "weather_score": float(row.weather_score) if row.weather_score is not None else None,
            "confidence_score": float(row.confidence_score) if row.confidence_score is not None else None,
            "severity_score": float(row.severity_score) if row.severity_score is not None else None,
            "case_count": int(row.case_count) if row.case_count is not None else 1,
            "radius_km": float(row.radius_km) if row.radius_km is not None else None,
            "window_days": int(row.window_days) if row.window_days is not None else None,
            "detected_at": row.detected_at.isoformat() if row.detected_at else None,
            "review_status": "pending",
        })
        
    return queue