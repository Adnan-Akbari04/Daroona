
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.medicine_lookup import find_medicines
from src.rag import ask_medicine


# 1. Search for medicine
medicine_name = "متفورمین"

matches = find_medicines(medicine_name)

# 2. Find the exact medicine
exact_matches = [
    medicine
    for medicine in matches
    if medicine["name"] == medicine_name
]

if len(exact_matches) != 1:
    print("Medicine not uniquely identified.")
    print("Candidates:", matches)
    raise SystemExit(1)

medicine = exact_matches[0]

print("Selected medicine:", medicine["name"])
print("Medicine ID:", medicine["id"])

# 3. Ask a question
question = "تداخل دارویی متفورمین با چه داروهایی است؟"

result = ask_medicine(
    question=question,
    medicine_id=medicine["id"],
    top_k=5
)

# 4. Display the answer
print("\nQUESTION:")
print(question)

print("\nANSWER:")
print(result["answer"])

# 5. Display sources
print("\nSOURCES:")

for source in result["sources"]:
    print(
        f"[{source['source_number']}] "
        f"{source['medicine']}"
    )
    print("URL:", source["source_url"])
    print("Chunk:", source["chunk_index"])
    print("Similarity:", round(source["similarity"], 4))
    print("-" * 50)
