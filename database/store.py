"""MySQL access. One short-lived connection per operation; no shared cursor."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import logging
import os

ROOT = Path(__file__).resolve().parents[1]
LOG = logging.getLogger(__name__)


class DatabaseError(RuntimeError):
    """Safe database error (no passwords or SQL payloads)."""


def settings():
    from dotenv import dotenv_values
    values = {**dotenv_values(ROOT / '.env', interpolate=False), **os.environ}
    mode = str(values.get('KYC_DB_MODE', 'off')).strip().lower()
    if mode not in {'off', 'mysql'}:
        raise DatabaseError('KYC_DB_MODE must be off or mysql.')
    return mode, values


def enabled():
    return settings()[0] == 'mysql'


def connect():
    mode, values = settings()
    if mode != 'mysql':
        raise DatabaseError('Set KYC_DB_MODE=mysql in .env first.')
    try:
        import mysql.connector
        host = values.get('KYC_DB_HOST', '127.0.0.1')
        if host not in {'127.0.0.1', 'localhost', '::1'}:
            raise DatabaseError('This development configuration supports local MySQL only.')
        user = values.get('KYC_DB_USER')
        password = values.get('KYC_DB_PASSWORD')
        if not user or user.lower() == 'root' or not password:
            raise DatabaseError('Configure a non-root MySQL user and password in .env.')
        return mysql.connector.connect(host=host, port=int(values.get('KYC_DB_PORT', '3306')),
            user=user, password=password, database=values.get('KYC_DB_NAME', 'kyc'),
            charset='utf8mb4', autocommit=False, use_pure=True, connection_timeout=5,
            read_timeout=15, write_timeout=15)
    except DatabaseError:
        raise
    except Exception as exc:
        LOG.warning('MySQL connection failed (%s, errno=%s)', type(exc).__name__, getattr(exc, 'errno', None))
        raise DatabaseError('Cannot connect to MySQL. Check server, .env, database and permissions.') from None


@contextmanager
def transaction():
    conn = connect()
    cur = None
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception as exc:
        try:
            conn.rollback()
        except Exception:
            LOG.warning('MySQL rollback failed')
        if isinstance(exc, DatabaseError):
            raise
        LOG.warning('MySQL operation failed (%s, errno=%s)', type(exc).__name__, getattr(exc, 'errno', None))
        raise DatabaseError('MySQL operation failed. Check schema and database permissions.') from None
    finally:
        if cur is not None:
            try:
                cur.close()
            except Exception:
                LOG.warning('MySQL cursor close failed')
        try:
            conn.close()
        except Exception:
            LOG.warning('MySQL connection close failed')


def dumps(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalogue_records(df):
    from kyc_core import record
    return [record(row) for _, row in df.iterrows()]


def verify_import(cur, name, sha, count):
    cur.execute('SELECT source_sha256, row_count FROM dataset_imports WHERE dataset_name=%s', (name,))
    if cur.fetchone() != (sha, count):
        raise DatabaseError('Database dataset is missing or stale. Run python -m database init.')


def active_catalogue(expected_df, expected_sha):
    if not enabled():
        return expected_df
    import pandas as pd
    from kyc_core import NUMERIC
    expected = catalogue_records(expected_df)
    with transaction() as cur:
        verify_import(cur, 'garden', expected_sha, len(expected))
        cur.execute('SELECT plant_id, common_name, scientific_name, category, confidence, attributes FROM plants ORDER BY catalogue_order')
        rows = cur.fetchall()
    actual = []
    for plant_id, name, scientific, category, confidence, payload in rows:
        try:
            obj = json.loads(payload)
        except (TypeError, ValueError):
            raise DatabaseError('Invalid MySQL catalogue payload. Reseed MySQL.') from None
        if not isinstance(obj, dict):
            raise DatabaseError('Invalid MySQL catalogue payload. Reseed MySQL.')
        if any(obj.get(key) != value for key, value in zip(('plant_id','common_name','scientific_name','category','confidence'), (plant_id,name,scientific,category,confidence))):
            raise DatabaseError('Database plant index differs from catalogue. Reseed the database.')
        actual.append(obj)
    if actual != expected:
        raise DatabaseError('MySQL catalogue differs from the trained catalogue. Reseed or retrain before serving.')
    df = pd.DataFrame(actual, columns=expected_df.columns)
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors='raise')
    return df


def save_prediction(module, action, model, inputs, result):
    if not enabled():
        return
    with transaction() as cur:
        cur.execute('INSERT INTO prediction_history (module_name, action_name, model_name, inputs, result) VALUES (%s,%s,%s,%s,%s)',
                    (module, action, model, dumps(inputs), dumps(result)))


def health():
    if not enabled():
        return {'status':'disabled','mode':'off'}
    from kyc_core import DATA, load_catalogue
    from field_crop.train import DATA as FIELD_DATA
    import pandas as pd
    garden = load_catalogue()
    active_catalogue(garden, digest(DATA))
    with transaction() as cur:
        verify_import(cur, 'field', digest(FIELD_DATA), len(pd.read_csv(FIELD_DATA)))
        cur.execute('SELECT COUNT(*) FROM field_crop_samples')
        count = cur.fetchone()[0]
        if count != len(pd.read_csv(FIELD_DATA)):
            raise DatabaseError('Field dataset row count differs. Reseed MySQL.')
        # Verify the history table exists without exposing history data.
        cur.execute('SELECT prediction_id FROM prediction_history LIMIT 1')
        cur.fetchall()
    return {'status':'connected','mode':'mysql','plants':len(garden),'field_samples':count}
