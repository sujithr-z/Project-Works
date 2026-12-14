"""
AI Vision Pipeline Runner Script
Executes full YOLOv8 / OpenCV / PyTorch pipeline on a sample image.
"""

import json
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai.image_detection.service import analyze_image


def main():
    sample_image = Path("data/sample/farmer002_1787826279.jpg")
    
    if len(sys.argv) > 1:
        sample_image = Path(sys.argv[1])

    if not sample_image.exists():
        print(f"Error: Image file '{sample_image}' not found.")
        sys.exit(1)

    print(f"--> Loading image: {sample_image}")
    image_bytes = sample_image.read_bytes()

    print("--> Executing AI Vision pipeline (Quality Gate -> YOLO -> Postprocessing -> Knowledge Base)...")
    result = analyze_image(image_bytes)

    print("\n" + "=" * 50)
    print("INFERENCE RESULT")
    print("=" * 50)
    print(f"Status:             {result.get('status')}")
    
    if result.get("status") == "success":
        print(f"Primary Diagnosis:  {result.get('diagnosis')}")
        print(f"Confidence:         {result.get('confidence', 0) * 100:.2f}%")
        print(f"Severity:           {result.get('severity')}")
        print(f"Leaf Coverage:      {result.get('coverage_percentage')}%")
        print(f"Detections Count:   {len(result.get('detections', []))}")
        print("\nFull Structured Output:")
        print(json.dumps(result, indent=2, default=str))
    elif result.get("status") == "rejected":
        print("Result: Image rejected by Quality Gate (Blurry/Low Quality).")
        print(json.dumps(result, indent=2, default=str))
    elif result.get("status") == "no_detection":
        print("Result: Sharp image, but no disease detected.")
        print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
