"""
YOLO Model Inference Engine using Ultralytics YOLOv8.

This module provides the thin inference wrapper around YOLOv8s for crop disease detection.
It loads the model once at initialization and exposes a simple detect() function for inference.
"""

import logging
from pathlib import Path
from typing import Optional

import numpy as np
import torch
from ultralytics import YOLO

from ai.image_detection.config import (
    DEFAULT_MODEL_PATH,
    FALLBACK_MODEL_PATH,
    DEFAULT_CONF_THRESHOLD,
    DEFAULT_IOU_THRESHOLD,
    DEFAULT_IMG_SIZE,
)

logger = logging.getLogger(__name__)


class YOLODetector:
    """
    Encapsulates YOLO model loading and inference.
    Uses singleton pattern to ensure model is loaded only once.
    """
    
    _instance: Optional["YOLODetector"] = None
    _model = None
    _model_path: Optional[Path] = None
    _device: Optional[str] = None
    
    def __init__(self, model_path: Optional[str | Path] = None):
        """
        Initialize the detector and load the model.
        
        Args:
            model_path: Path to model weights. If None, uses DEFAULT_MODEL_PATH.
        """
        self.model_path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        self._load_model()
    
    def _load_model(self):
        """Load YOLO model weights and determine compute device."""
        target_path = self.model_path
        
        if not target_path.exists():
            if FALLBACK_MODEL_PATH.exists():
                logger.warning(
                    f"Model not found at {target_path}, using fallback {FALLBACK_MODEL_PATH}"
                )
                target_path = FALLBACK_MODEL_PATH
            else:
                raise FileNotFoundError(
                    f"Model weights file not found at {self.model_path} or fallback {FALLBACK_MODEL_PATH}"
                )
        
        # Determine compute device: CUDA if available, otherwise CPU
        if torch.cuda.is_available():
            self._device = "cuda"
            logger.info("Using CUDA device for inference")
        else:
            self._device = "cpu"
            logger.info("Using CPU device for inference")
        
        try:
            self._model = YOLO(str(target_path))
            self.actual_model_path = target_path
            logger.info(f"Successfully loaded YOLO model from {target_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to load YOLO model: {e}") from e
    
    @classmethod
    def get_detector(cls, model_path: Optional[str | Path] = None) -> "YOLODetector":
        """
        Singleton accessor for efficient reuse.
        Returns the same instance if model path hasn't changed.
        """
        req_path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        
        if cls._instance is None or cls._model_path != req_path:
            cls._instance = cls(req_path)
            cls._model_path = req_path
        
        return cls._instance
    
    def detect(
        self,
        image: np.ndarray,
        conf_threshold: float = DEFAULT_CONF_THRESHOLD,
        iou_threshold: float = DEFAULT_IOU_THRESHOLD,
        imgsz: int = DEFAULT_IMG_SIZE,
    ) -> list[dict]:
        """
        Run inference on a preprocessed image array.
        
        Args:
            image: Preprocessed image as numpy array (640x640, normalized).
            conf_threshold: Confidence threshold for detections.
            iou_threshold: IoU threshold for NMS.
            imgsz: Image size for inference.
            
        Returns:
            List of detection dictionaries with keys:
            - bbox: [x1, y1, x2, y2] in pixel coordinates
            - class_id: Integer class index
            - class_label: String class name
            - confidence: Float confidence score (0.0-1.0)
            
        Raises:
            RuntimeError: If inference fails.
        """
        if self._model is None:
            raise RuntimeError("Model not loaded. Call get_detector() first.")
        
        try:
            results = self._model.predict(
                source=image,
                conf=conf_threshold,
                iou=iou_threshold,
                imgsz=imgsz,
                device=self._device,
                verbose=False,
            )
            
            detections = []
            raw_names = self._model.names or {}
            
            if results and len(results) > 0:
                result = results[0]
                boxes = result.boxes
                
                if boxes is not None and len(boxes) > 0:
                    # Convert tensors to numpy arrays
                    xyxy = boxes.xyxy.cpu().numpy()
                    confs = boxes.conf.cpu().numpy()
                    clss = boxes.cls.cpu().numpy()
                    
                    for i in range(len(confs)):
                        c_id = int(clss[i])
                        c_name = raw_names.get(c_id, str(c_id))
                        
                        # Convert bbox coordinates to plain Python floats
                        box = [float(round(coord, 2)) for coord in xyxy[i]]
                        conf = float(round(confs[i], 4))
                        
                        detections.append({
                            "bbox": box,
                            "class_id": c_id,
                            "class_label": c_name,
                            "confidence": conf,
                        })
            
            return detections
            
        except Exception as e:
            raise RuntimeError(f"YOLO inference failed: {e}") from e


def detect(image: np.ndarray) -> list[dict]:
    """
    Public API for running YOLO inference on a preprocessed image.
    
    This is the main entry point for the detector module.
    It uses the singleton YOLODetector instance to ensure the model is loaded only once.
    
    Args:
        image: Preprocessed image as numpy array (640x640, normalized).
        
    Returns:
        List of detection dictionaries with keys:
        - bbox: [x1, y1, x2, y2] in pixel coordinates
        - class_id: Integer class index
        - class_label: String class name
        - confidence: Float confidence score (0.0-1.0)
        
        Returns empty list [] if no detections found (not an error).
        
    Raises:
        RuntimeError: If model loading or inference fails.
        FileNotFoundError: If model weights file not found.
        
    Example:
        >>> from ai.image_detection.inference.detector import detect
        >>> import numpy as np
        >>> image = np.random.rand(640, 640, 3)  # Preprocessed image
        >>> detections = detect(image)
        >>> print(detections)
        [
            {
                "bbox": [124.5, 83.2, 412.7, 366.1],
                "class_id": 3,
                "class_label": "late_blight",
                "confidence": 0.91
            }
        ]
    """
    detector = YOLODetector.get_detector()
    return detector.detect(image)