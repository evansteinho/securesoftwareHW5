"""
Seed script — populates the database with test users and accounts.

DEFENSE: Password Hashing
Even in seed data, we NEVER store plaintext passwords in the database.
We use werkzeug's generate_password_hash (PBKDF2-SHA256) to hash every
password before insertion, exactly as the application does at registration.
"""

import sqlite3
from werkzeug.security import generate_password_hash

DATABASE = "carbon_credits.db"


def seed():
    """Create the database, apply schema, and insert test data."""
    db = sqlite3.connect(DATABASE)

    # Apply schema
    with open("schema.sql", "r") as f:
        db.executescript(f.read())

    # DEFENSE: Password Storage
    # All passwords are hashed with PBKDF2-SHA256 before storage.
    # Each call to generate_password_hash produces a unique salt,
    # so even identical passwords will have different hashes.
    users = [
        ("alice@example.com", "Alice Green", generate_password_hash("password1")),
        ("bob@example.com", "Bob Forest", generate_password_hash("password2")),
        ("carol@example.com", "Carol Meadow", generate_password_hash("password3")),
    ]

    for email, name, pw_hash in users:
        db.execute(
            "INSERT OR IGNORE INTO users (email, name, password) VALUES (?, ?, ?)",
            (email, name, pw_hash),
        )

    # Give each user some carbon credit accounts
    accounts = [
        ("alice@example.com", 1000),
        ("alice@example.com", 500),
        ("bob@example.com", 750),
        ("carol@example.com", 2000),
    ]

    # Only insert if accounts table is empty (idempotent seed)
    existing = db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
    if existing == 0:
        for owner, balance in accounts:
            db.execute(
                "INSERT INTO accounts (owner, balance) VALUES (?, ?)",
                (owner, balance),
            )

    db.commit()
    db.close()
    print("Database seeded successfully!")
    print("Test users:")
    print("  alice@example.com / password1")
    print("  bob@example.com   / password2")
    print("  carol@example.com / password3")


if __name__ == "__main__":
    seed()
