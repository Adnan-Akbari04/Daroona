
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.ocr import extract_text
from src.medicine_matcher import match_medicines

# 1. Read image
image_path = (
    BASE_DIR / "data" / "test_images" / "medicine6.jpg"
)

# 2. Extract text
ocr_text = extract_text(str(image_path))

print("\nEXTRACTED TEXT:")
print(ocr_text)

# 3. Find medicine candidates
matches = match_medicines(
    ocr_text=ocr_text,
    top_k=5
)

print("\nPOSSIBLE MEDICINES:")

for index, medicine in enumerate(matches, 1):
    print(
        f"{index}. {medicine['name']} "
        f"(ID: {medicine['medicine_id']}, "
        f"Score: {medicine['score']})"
    )
