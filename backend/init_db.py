"""Standalone database & sample policy initialization script."""
from backend.database import init_db
from backend.database import db_session
from backend.seed_data import seed_database


def main() -> None:
    init_db()
    with db_session() as conn:
        seed_database(conn)
    print("PolicyPilot database and 30-page synthetic sample policy initialized successfully.")


if __name__ == "__main__":
    main()

