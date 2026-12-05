
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.medicine_matcher import match_medicines

ocr_text = """
متفورمين
500 mg
قرص خوراکی
30 عدد
"""

matches = match_medicines(
    ocr_text=ocr_text,
    top_k=5
)

print("OCR text:")
print(ocr_text)

print("\nMedicine candidates:")

for match in matches:
    print(
        f"ID: {match['medicine_id']} | "
        f"Name: {match['name']} | "
        f"Score: {match['score']}"
    )
