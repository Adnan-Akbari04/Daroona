from src.database import get_connection


def test_connection():
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT current_database(), current_user;")
                database, user = cursor.fetchone()

                print("Connection successful!")
                print(f"Database: {database}")
                print(f"User: {user}")

                cursor.execute("SELECT COUNT(*) FROM medicines;")
                print(f"Total medicines: {cursor.fetchone()[0]}")

    except Exception as error:
        print(f"Connection failed: {error}")


if __name__ == "__main__":
    test_connection()