import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.ocr import extract_text

image_path = BASE_DIR / "data" / "test_images" / "medicine3.jpg"

if not image_path.exists():
    raise FileNotFoundError(image_path)

text = extract_text(str(image_path))

print("EXTRACTED TEXT:")
print("=" * 40)
print(text)
