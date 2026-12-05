from src.database import get_connection


def find_medicines(name: str) -> list[dict]:

    name = name.strip()

    if not name:
        return []

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT id, name_fa, source_url
                FROM medicines
                WHERE name_fa ILIKE %s
                ORDER BY
                    CASE
                        WHEN LOWER(name_fa) = LOWER(%s)
                        THEN 0
                        ELSE 1
                    END,
                    name_fa
                LIMIT 10
            """, (
                f"%{name}%",
                name
            ))

            rows = cursor.fetchall()

    return [
        {
            "id": row[0],
            "name": row[1],
            "source_url": row[2]
        }
        for row in rows
    ]
