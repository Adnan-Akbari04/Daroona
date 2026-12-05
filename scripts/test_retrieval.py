
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.retrieval import search_medicines


question = "عوارض جانبی متفورمین چیست؟"

results = search_medicines(
    question=question,
    medicine_name="متفورمین",
    top_k=5
)

print("Question:", question)
print("Results found:", len(results))

for index, result in enumerate(results, 1):

    print(f"\n{'=' * 50}")
    print(f"RESULT {index}")
    print(f"{'=' * 50}")

    print("Medicine:", result["medicine_name"])

    print(
        "Similarity:",
        round(result["similarity"], 4)
    )

    print("Chunk:", result["chunk_index"])

    print("Source:", result["source_url"])

    print("\nContent:")
    print(result["content"])
