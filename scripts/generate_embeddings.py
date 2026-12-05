import sys
from pathlib import Path

import numpy as np
from pgvector.psycopg import register_vector

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.database import get_connection
from src.embeddings import embed_documents

BATCH_SIZE = 8


def generate_embeddings():

    processed = 0

    with get_connection() as conn:

        register_vector(conn)
        conn.commit()

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*)
                FROM medicine_chunks
                WHERE embedding IS NULL
            """)

            total = cursor.fetchone()[0]

        print("Chunks to embed:", total)

        while True:

            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        c.id,
                        m.name_fa,
                        c.chunk_text
                    FROM medicine_chunks c
                    JOIN medicines m
                        ON m.id = c.medicine_id
                    WHERE c.embedding IS NULL
                    ORDER BY c.id
                    LIMIT %s
                """, (BATCH_SIZE,))

                rows = cursor.fetchall()

            if not rows:
                break

            texts = [
                f"دارو: {name}\n{chunk}"
                for _, name, chunk in rows
            ]

            # Generate embeddings with LangChain
            vectors = embed_documents(texts)

            if len(vectors) != len(rows):
                raise ValueError("Embedding count mismatch")

            with conn.cursor() as cursor:
                for (chunk_id, _, _), vector in zip(rows, vectors):

                    embedding = np.asarray(
                        vector,
                        dtype=np.float32
                    )

                    if embedding.shape != (768,):
                        raise ValueError(
                            "Unexpected embedding dimensions"
                        )

                    if not np.isfinite(embedding).all():
                        raise ValueError(
                            "Invalid embedding values"
                        )

                    cursor.execute("""
                        UPDATE medicine_chunks
                        SET embedding = %s
                        WHERE id = %s
                    """, (embedding, chunk_id))

            conn.commit()

            processed += len(rows)

            print(f"Embedded: {processed}/{total}")

    print("Embedding generation completed!")


if __name__ == "__main__":
    generate_embeddings()
