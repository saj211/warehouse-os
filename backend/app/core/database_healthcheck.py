from sqlalchemy import text

from backend.app.core.database import engine


def test_database_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT current_database(), current_user")
        )

        database, user = result.fetchone()

        print(f"Database: {database}")
        print(f"User: {user}")


if __name__ == "__main__":
    test_database_connection()
