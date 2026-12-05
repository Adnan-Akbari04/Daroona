
import sys
import json
import hashlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.database import get_connection

DATA_DIR = BASE_DIR / "data" / "processed" / "boroshor"


def import_medicines():
    files = sorted(DATA_DIR.glob("*.json"))

    print("Medicine files found:", len(files))

    if not files:
        raise FileNotFoundError(DATA_DIR)

    inserted = 0
    updated = 0
    unchanged = 0
    failed = 0

    with get_connection() as conn:

        for file_path in files:
            try:
                with open(file_path, encoding="utf-8") as f:
                    medicine = json.load(f)

                name = medicine["name_fa"].strip()
                content = medicine["content"].strip()
                source_url = medicine["source_url"].strip()
                crawled_at = medicine.get("crawled_at")

                if not name or not source_url or len(content) < 300:
                    raise ValueError("Invalid medicine document")

                # Detect future changes to the source article
                content_hash = hashlib.sha256(
                    content.encode("utf-8")
                ).hexdigest()

                with conn.cursor() as cursor:

                    cursor.execute(
                        """
                        SELECT id, content_hash, name_fa
                        FROM medicines
                        WHERE source_url = %s
                        """,
                        (source_url,)
                    )

                    existing = cursor.fetchone()

                    if existing is None:
                        cursor.execute(
                            """
                            INSERT INTO medicines
                            (name_fa, source_url, content,
                             crawled_at, content_hash)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (
                                name, source_url, content,
                                crawled_at, content_hash
                            )
                        )
                        inserted += 1

                    elif (
                        existing[1] != content_hash
                        or existing[2] != name
                    ):
                        medicine_id = existing[0]

                        cursor.execute(
                            """
                            UPDATE medicines
                            SET name_fa = %s,
                                content = %s,
                                crawled_at = %s,
                                content_hash = %s
                            WHERE id = %s
                            """,
                            (
                                name, content, crawled_at,
                                content_hash, medicine_id
                            )
                        )

                        # Old embeddings no longer match the article
                        cursor.execute(
                            """
                            DELETE FROM medicine_chunks
                            WHERE medicine_id = %s
                            """,
                            (medicine_id,)
                        )
                        updated += 1

                    else:
                        unchanged += 1

                # Save this document independently
                conn.commit()

            except (
                OSError, ValueError, KeyError,
                TypeError, json.JSONDecodeError,
                Exception
            ) as error:
                conn.rollback()
                failed += 1
                print(f"Failed: {file_path.name}: {error}")

    print("\nImport complete!")
    print("Inserted:", inserted)
    print("Updated:", updated)
    print("Unchanged:", unchanged)
    print("Failed:", failed)


if __name__ == "__main__":
    import_medicines()
