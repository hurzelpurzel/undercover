"""Rebuild the UnderCover database from data/."""

from backend import db


def main() -> None:
    """Reset the database and report what it holds."""
    db.reset()
    with db.connect() as connection:
        claims = connection.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
        policies = connection.execute("SELECT COUNT(*) FROM policies").fetchone()[0]
        customers = connection.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    print(f"Seeded {claims} claims, {policies} policies, {customers} customers.")


if __name__ == "__main__":
    main()
