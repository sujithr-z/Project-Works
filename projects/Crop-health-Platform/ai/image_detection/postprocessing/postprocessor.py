"""
Postprocessor for YOLO detections.

Converts raw detection bounding boxes into image-space coverage metrics
and four-tier severity classification.

This module is stateless and performs only geometric calculations.
It does NOT:
- Run YOLO inference
- Perform disease taxonomy lookup
- Generate advisories
- Access databases or PostGIS

Note: Coverage is an image-space bounding-box proxy for affected leaf surface,
not a true lesion/leaf-pixel area measurement. It should be understood as a
geometric approximation suitable for V1.1 severity classification.
"""

from typing import Any


# ---------------------------------------------------------------------------
# Severity thresholds (V1.1 engineering values — to be calibrated against
# labelled agricultural imagery)
# ---------------------------------------------------------------------------

LOW_MAX = 5.0
MODERATE_MAX = 15.0
HIGH_MAX = 30.0


class InvalidDetectionError(Exception):
    """Raised when a detection bounding box is geometrically invalid after clipping."""
    pass


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _clip_bbox(bbox: list[float], width: int, height: int) -> list[float]:
    """Clip bounding box coordinates to image bounds [0, width] x [0, height]."""
    x1, y1, x2, y2 = bbox
    x1 = max(0.0, min(float(x1), float(width)))
    y1 = max(0.0, min(float(y1), float(height)))
    x2 = max(0.0, min(float(x2), float(width)))
    y2 = max(0.0, min(float(y2), float(height)))
    return [x1, y1, x2, y2]


def _validate_bbox(bbox: list[float]) -> None:
    """Validate that a clipped bounding box has positive area."""
    x1, y1, x2, y2 = bbox
    if x2 <= x1 or y2 <= y1:
        raise InvalidDetectionError(
            f"Invalid bounding box after clipping: {bbox}. "
            "Box must have positive area (x2 > x1 and y2 > y1)."
        )


def _bbox_area(bbox: list[float]) -> float:
    """Calculate the area of a bounding box."""
    x1, y1, x2, y2 = bbox
    return (x2 - x1) * (y2 - y1)


def _union_area(bboxes: list[list[float]]) -> float:
    """
    Calculate the union area of multiple bounding boxes using coordinate compression.

    This correctly handles overlapping boxes without double-counting.
    Algorithm:
        1. Collect all unique x- and y-coordinates from all boxes.
        2. Form a grid of cells from adjacent coordinate pairs.
        3. For each cell, check if any box covers it entirely.
        4. Sum the areas of all covered cells.

    Complexity: O(n^3) where n is the number of unique coordinates — acceptable
    for the small number of detections typical in agricultural leaf images.
    """
    if not bboxes:
        return 0.0

    # Collect unique x and y coordinates
    xs = sorted({x for bbox in bboxes for x in (bbox[0], bbox[2])})
    ys = sorted({y for bbox in bboxes for y in (bbox[1], bbox[3])})

    if len(xs) < 2 or len(ys) < 2:
        return 0.0

    union = 0.0

    # For each cell in the compressed grid
    for i in range(len(xs) - 1):
        cell_x1, cell_x2 = xs[i], xs[i + 1]
        cell_width = cell_x2 - cell_x1

        for j in range(len(ys) - 1):
            cell_y1, cell_y2 = ys[j], ys[j + 1]
            cell_height = cell_y2 - cell_y1

            # Check if any box covers this cell entirely
            for bbox in bboxes:
                if (bbox[0] <= cell_x1 and bbox[2] >= cell_x2 and
                        bbox[1] <= cell_y1 and bbox[3] >= cell_y2):
                    union += cell_width * cell_height
                    break

    return union


def _classify_severity(coverage_percentage: float) -> str:
    """Classify severity based on coverage percentage using named thresholds."""
    if coverage_percentage < LOW_MAX:
        return "Low"
    elif coverage_percentage < MODERATE_MAX:
        return "Moderate"
    elif coverage_percentage < HIGH_MAX:
        return "High"
    else:
        return "Severe"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def postprocess_detections(
    detections: list[dict],
    image_width: int = 640,
    image_height: int = 640,
) -> dict:
    """
    Postprocess YOLO detections into coverage metrics and severity classification.

    Args:
        detections: List of detection dictionaries from detector.py.
                   Each must have 'bbox': [x1, y1, x2, y2] in pixel coordinates
                   of the inference image.
        image_width: Width of the inference image (default 640).
        image_height: Height of the inference image (default 640).

    Returns:
        Dictionary with:
        - detections: List of enriched detection dicts, each containing:
            - bbox: Clipped [x1, y1, x2, y2] in pixel coordinates
            - class_id: Integer class index
            - class_label: String class name
            - confidence: Float confidence score (preserved from detector)
            - coverage_percentage: Float percentage of image area covered by this box
            - severity: String severity classification for this detection
        - total_coverage_percentage: Float union-based aggregate coverage percentage
        - overall_severity: String severity derived from aggregate coverage

    Raises:
        InvalidDetectionError: If any bounding box is invalid after clipping
            (x2 <= x1 or y2 <= y1).

    Example:
        >>> detections = [
        ...     {
        ...         "bbox": [100.0, 100.0, 300.0, 300.0],
        ...         "class_id": 3,
        ...         "class_label": "late_blight",
        ...         "confidence": 0.91,
        ...     }
        ... ]
        >>> result = postprocess_detections(detections, 640, 640)
        >>> result["total_coverage_percentage"]
        9.77
        >>> result["overall_severity"]
        'Moderate'
    """
    image_area = float(image_width * image_height)

    # Handle empty detections — valid result, not an error
    if not detections:
        return {
            "detections": [],
            "total_coverage_percentage": 0.0,
            "overall_severity": "Low",
        }

    processed_detections = []
    clipped_bboxes = []

    for detection in detections:
        bbox = detection["bbox"]

        # Clip to image bounds
        clipped = _clip_bbox(bbox, image_width, image_height)

        # Validate that the clipped box still has positive area
        _validate_bbox(clipped)

        # Calculate per-detection coverage
        area = _bbox_area(clipped)
        coverage_pct = (area / image_area) * 100.0
        severity = _classify_severity(coverage_pct)

        processed = {
            "bbox": clipped,
            "class_id": detection["class_id"],
            "class_label": detection["class_label"],
            "confidence": detection["confidence"],
            "coverage_percentage": round(coverage_pct, 2),
            "severity": severity,
        }
        processed_detections.append(processed)
        clipped_bboxes.append(clipped)

    # Calculate union-based aggregate coverage (no double-counting of overlaps)
    union_area = _union_area(clipped_bboxes)
    total_coverage_pct = (union_area / image_area) * 100.0

    # Overall severity is derived from aggregate coverage, not highest individual
    overall_severity = _classify_severity(total_coverage_pct)

    return {
        "detections": processed_detections,
        "total_coverage_percentage": round(total_coverage_pct, 2),
        "overall_severity": overall_severity,
    }