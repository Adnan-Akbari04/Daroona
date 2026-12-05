import sys
from pathlib import Path

# Add project root to Python import path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.database import get_connection
from src.chunking import split_text


def create_chunks():
    total_chunks = 0
    processed = 0

    # Connect to PostgreSQL
    with get_connection() as conn:

        # Retrieve all medicine documents
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT id, name_fa, content
                FROM medicines
                ORDER BY id
            """)

            medicines = cursor.fetchall()

        print("Medicines found:", len(medicines))

        # Process each medicine
        for medicine_id, name, content in medicines:

            chunks = split_text(content)

            # Each medicine is its own transaction
            with conn.transaction():
                with conn.cursor() as cursor:

                    # Remove old chunks for this medicine
                    cursor.execute("""
                        DELETE FROM medicine_chunks
                        WHERE medicine_id = %s
                    """, (medicine_id,))

                    # Insert new chunks
                    for index, chunk in enumerate(chunks):
                        cursor.execute("""
                            INSERT INTO medicine_chunks (
                                medicine_id,
                                chunk_index,
                                chunk_text
                            )
                            VALUES (%s, %s, %s)
                        """, (
                            medicine_id,
                            index,
                            chunk
                        ))

            processed += 1
            total_chunks += len(chunks)

            print(
                f"[{processed}/{len(medicines)}] "
                f"{name}: {len(chunks)} chunks"
            )

    print("\nChunking completed!")
    print("Medicines processed:", processed)
    print("Total chunks created:", total_chunks)


if __name__ == "__main__":
    create_chunks()
