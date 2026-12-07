"""Ordered MySQL schema migrations. Existing reference and prediction rows are preserved."""
import hashlib

from database import store


MIGRATIONS = (
    (1, 'schema.sql'),
    (4, 'migrations/004_public_history.sql'),
)


def lock_database(cur):
    # The lock belongs to this connection and remains held through commit or rollback.
    cur.execute("SELECT GET_LOCK(CONCAT('kyc:', LEFT(SHA2(DATABASE(), 256), 48)), 10)")
    if cur.fetchone() != (1,):
        raise store.DatabaseError('Another KYC database setup is still running.', 'migration_locked')


def apply(cur):
    cur.execute(
        'CREATE TABLE IF NOT EXISTS schema_migrations ('
        'version INT UNSIGNED PRIMARY KEY, source_sha256 CHAR(64) NOT NULL, '
        'applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP'
        ') ENGINE=InnoDB DEFAULT CHARSET=utf8mb4'
    )
    cur.execute('SELECT version, source_sha256 FROM schema_migrations ORDER BY version')
    applied = dict(cur.fetchall())
    # Versions 2 and 3 belong to older installations. Leave their tables intact.
    available = {1, 2, 3, 4}
    if applied.keys() - available:
        raise store.DatabaseError('The database schema is newer than this application.', 'schema_version_mismatch')
    for version, name in MIGRATIONS:
        path = store.ROOT / 'database' / name
        # The migration identity survives Windows checkout line-ending conversion.
        source = path.read_text(encoding='utf-8')
        sha = hashlib.sha256(source.encode('utf-8')).hexdigest()
        if version in applied:
            if applied[version] != sha:
                raise store.DatabaseError(f'Database migration {version} checksum changed.', 'migration_checksum')
            continue
        # All statements are idempotent. A failed DDL migration can be interrupted and retried.
        for statement in source.split(';'):
            if statement.strip():
                cur.execute(statement.strip())
        cur.execute('INSERT INTO schema_migrations (version, source_sha256) VALUES (%s,%s)', (version, sha))
    return {'status': 'migrated', 'schema_version': MIGRATIONS[-1][0]}


def migrate():
    with store.transaction() as cur:
        lock_database(cur)
        return apply(cur)
