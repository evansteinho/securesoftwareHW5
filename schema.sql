-- ============================================================================
-- SCHEMA: Carbon Credits Trading Platform
-- ============================================================================
-- This schema defines the database structure for our secure web application.
-- We use SQLite for simplicity, but the security principles apply to any RDBMS.
-- ============================================================================

-- DEFENSE: Data Integrity via Schema Constraints
-- The CHECK and NOT NULL constraints enforce data integrity at the database level.
-- Even if application-level validation is bypassed, the database will reject
-- invalid data (e.g., negative balances). This is defense-in-depth.

CREATE TABLE IF NOT EXISTS users (
    -- Email serves as the primary key (unique identifier for each user).
    email TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    -- DEFENSE: Password Storage Security
    -- This column stores PBKDF2-SHA256 salted hashes, NEVER plaintext passwords.
    -- Even if the database is compromised, attackers cannot recover passwords
    -- without brute-forcing each hash individually (the salt prevents rainbow tables).
    password TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Foreign key links each account to its owner (a user).
    owner TEXT NOT NULL REFERENCES users(email),
    -- DEFENSE: Database-Level Validation
    -- CHECK(balance >= 0) prevents negative balances at the DB level.
    -- This is a safety net in case application logic is bypassed or has bugs.
    -- An attacker cannot manipulate SQL to set a negative balance.
    balance INTEGER NOT NULL DEFAULT 0 CHECK(balance >= 0)
);
