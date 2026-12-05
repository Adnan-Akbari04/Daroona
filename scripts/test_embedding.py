
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.embeddings import embed_documents, embed_query

texts = [
    "متفورمین برای کنترل قند خون استفاده می‌شود.",
    "عوارض شایع متفورمین شامل تهوع و اسهال است."
]

vectors = embed_documents(texts)

print("Documents embedded:", len(vectors))
print("Vector dimensions:", len(vectors[0]))

question = "عوارض متفورمین چیست؟"

query_vector = embed_query(question)

print("Query dimensions:", len(query_vector))
print("First 5 values:", query_vector[:5])
