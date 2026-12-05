import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.medicine_lookup import find_medicines

results = find_medicines("متفورمین")

for medicine in results:
    print(
        medicine["id"],
        medicine["name"],
        medicine["source_url"]
    )
