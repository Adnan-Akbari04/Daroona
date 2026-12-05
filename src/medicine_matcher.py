import re
import unicodedata

from rapidfuzz import fuzz

from src.database import get_connection


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)

    text = text.replace("ي", "ی")
    text = text.replace("ك", "ک")
    text = text.replace("\u200c", " ")

    text = re.sub(r"\s+", " ", text)

    return text.strip().casefold()


def match_medicines(
    ocr_text: str,
    top_k: int = 5
) -> list[dict]:

    if not ocr_text.strip():
        return []

    if top_k < 1:
        raise ValueError("top_k must be positive")

    # 1. Normalize recognized lines
    lines = [
        normalize_text(line)
        for line in ocr_text.splitlines()
        if line.strip()
    ]

    # 2. Load medicine names from PostgreSQL
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT id, name_fa, source_url
                FROM medicines
            """)

            medicines = cursor.fetchall()

    candidates = []

    # 3. Compare names with OCR text
    for medicine_id, name, source_url in medicines:

        normalized_name = normalize_text(name)

        if not normalized_name:
            continue

        best_score = 0

        for line in lines:
            # Exact line match
            if normalized_name == line:
                score = 100

            # Whole name appears inside the line
            elif normalized_name in line:
                score = 95

            # Fuzzy matching
            else:
                score = fuzz.ratio(
                    normalized_name,
                    line
                )

            best_score = max(best_score, score)

        if best_score >= 60:
            candidates.append({
                "medicine_id": medicine_id,
                "name": name,
                "source_url": source_url,
                "score": round(best_score, 2)
            })

    # 4. Sort by similarity score
    candidates.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return candidates[:top_k]
