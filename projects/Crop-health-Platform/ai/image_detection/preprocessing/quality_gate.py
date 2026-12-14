"""
Image Preprocessor and Quality Gate for agricultural leaf image validation.

This module serves as the first server-side stage of the AI Vision pipeline.
It validates uploaded crop images by checking for corruption, minimum dimensions,
and calculating the Laplacian variance to detect blur before passing to YOLO inference.
"""

import cv2
import numpy as np


class InvalidImageError(Exception):
    """Raised when the provided image bytes are empty, corrupted, or invalid."""
    pass


class ImageQualityGate:
    """Object-oriented quality gate wrapper around evaluate_image_quality."""

    def __init__(self, blur_threshold: float = 100.0):
        self.blur_threshold = blur_threshold

    def validate_image(self, image_bytes: bytes) -> dict:
        try:
            res = evaluate_image_quality(image_bytes, self.blur_threshold)
            return {
                "is_valid": res["passed"],
                "variance": res["score"],
                "threshold": res["threshold"],
            }
        except InvalidImageError:
            return {
                "is_valid": False,
                "variance": 0.0,
                "threshold": self.blur_threshold,
            }


DEFAULT_BLUR_THRESHOLD = 100.0


def _decode_image(image_bytes: bytes) -> np.ndarray:
    """
    Decodes raw image bytes into a NumPy array using OpenCV.
    
    Args:
        image_bytes: Raw bytes of the image file.
        
    Returns:
        Decoded BGR image as a NumPy array.
        
    Raises:
        InvalidImageError: If the bytes cannot be decoded into a valid image.
    """
    img_array = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    
    if img is None:
        raise InvalidImageError(
            "Failed to decode image bytes. The data may be corrupted or not a valid image format."
        )
        
    return img


def _validate_dimensions(image: np.ndarray) -> None:
    """
    Validates that the decoded image meets minimum dimension requirements.
    
    Args:
        image: Decoded BGR image as a NumPy array.
        
    Raises:
        InvalidImageError: If the image matrix is empty or resolution is too low.
    """
    if image is None or image.size == 0:
        raise InvalidImageError("Decoded image matrix is empty.")
    
    h, w = image.shape[:2]
    if w < 3 or h < 3:
        raise InvalidImageError(
            f"Image resolution too low ({w}x{h}). Minimum required is 3x3 pixels."
        )


def _calculate_laplacian_variance(image: np.ndarray) -> float:
    """
    Calculates the variance of the Laplacian to determine image sharpness.
    
    Args:
        image: Decoded BGR image as a NumPy array.
        
    Returns:
        The Laplacian variance score as a float.
    """
    # Resize to 640x640 as required by the V1.1 vision pipeline
    resized_img = cv2.resize(image, (640, 640), interpolation=cv2.INTER_AREA)
    
    # Convert to grayscale for single-channel intensity analysis
    gray = cv2.cvtColor(resized_img, cv2.COLOR_BGR2GRAY)
    
    # Calculate Laplacian using 64-bit float to preserve signed second-derivative values
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    
    return float(laplacian.var())


def evaluate_image_quality(image_bytes: bytes, threshold: float = DEFAULT_BLUR_THRESHOLD) -> dict:
    """
    Evaluates the quality of an image based on Laplacian variance.
    
    Args:
        image_bytes: Raw bytes of the image file.
        threshold: The minimum variance score required to pass the quality gate.
                   Defaults to 100.0 as specified in the V1.1 architecture.
                   
    Returns:
        A dictionary containing:
            - passed (bool): True if the score meets or exceeds the threshold.
            - score (float): The calculated Laplacian variance.
            - threshold (float): The threshold used for evaluation.
            
    Raises:
        InvalidImageError: If the image bytes are empty, corrupted, non-image data,
                           or below the minimum dimension requirements.
    """
    if not image_bytes:
        raise InvalidImageError("Image bytes are empty.")
    
    img = _decode_image(image_bytes)
    _validate_dimensions(img)
    score = _calculate_laplacian_variance(img)
    
    return {
        "passed": score >= threshold,
        "score": score,
        "threshold": float(threshold)
    }