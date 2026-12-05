import numpy as np
from pgvector.psycopg import register_vector

from src.database import get_connection
from src.embeddings import embed_query


def search_medicines(
    question: str,
    medicine_id: int | None = None,
    top_k: int = 5
) -> list[dict]:

    if not question.strip():
        raise ValueError("Question cannot be empty")

    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20")

    # 1. Generate the question embedding
    query_vector = np.asarray(
        embed_query(question),
        dtype=np.float32
    )

    if query_vector.shape != (768,):
        raise ValueError("Invalid query embedding dimensions")

    results = []

    # 2. Connect to PostgreSQL
    with get_connection() as conn:
        register_vector(conn)

        with conn.cursor() as cursor:

            if medicine_id is not None:
                # Search within the identified medicine

                cursor.execute(
                    """
                    SELECT
                        m.id,
                        m.name_fa,
                        m.source_url,
                        c.chunk_index,
                        c.chunk_text,
                        1 - (c.embedding <=> %s) AS similarity
                    FROM medicine_chunks AS c
                    JOIN medicines AS m
                        ON m.id = c.medicine_id
                    WHERE c.embedding IS NOT NULL
                      AND c.medicine_id = %s
                    ORDER BY c.embedding <=> %s
                    LIMIT %s
                    """,
                    (
                        query_vector,
                        medicine_id,
                        query_vector,
                        top_k
                    )
                )


            else:
                # Search across all medicines
                cursor.execute(
                    """
                    SELECT
                        m.id,
                        m.name_fa,
                        m.source_url,
                        c.chunk_index,
                        c.chunk_text,
                        1 - (c.embedding <=> %s) AS similarity
                    FROM medicine_chunks AS c
                    JOIN medicines AS m
                        ON m.id = c.medicine_id
                    WHERE c.embedding IS NOT NULL
                    ORDER BY c.embedding <=> %s
                    LIMIT %s
                    """,
                    (
                        query_vector,
                        query_vector,
                        top_k
                    )
                )

            rows = cursor.fetchall()

    # 3. Convert results to Python dictionaries
    for medicine_id, name, url, index, text, similarity in rows:
        results.append({
            "medicine_id": medicine_id,
            "medicine_name": name,
            "source_url": url,
            "chunk_index": index,
            "content": text,
            "similarity": float(similarity)
        })

    return results
