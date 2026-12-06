"""MySQL access. One short-lived connection per operation; no shared cursor."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
import hashlib
import json
import logging
import os

ROOT = Path(__file__).resolve().parents[1]
LOG = logging.getLogger(__name__)
prediction_user = ContextVar('prediction_user', default=None)
prediction_session_hash = ContextVar('prediction_session_hash', default=None)


def _ensure_connector_tls_compatibility():
    """Let Connector/Python import on OpenSSL builds without legacy TLS constants.

    Connector/Python reads these names while importing its network module even
    though it rejects TLS 1.0 and 1.1. On builds that omit the deprecated names,
    alias them to the modern client protocol; that context requires TLS 1.2 or
    newer. The connector's own version validation continues to restrict TLS to
    its supported versions.
    """
    import ssl

    modern_client_protocol = ssl.PROTOCOL_TLS_CLIENT
    for name in ('PROTOCOL_TLSv1', 'PROTOCOL_TLSv1_1', 'PROTOCOL_TLSv1_2'):
        if not hasattr(ssl, name):
            setattr(ssl, name, modern_client_protocol)


_ensure_connector_tls_compatibility()


class DatabaseError(RuntimeError):
    """Safe database error (no passwords or SQL payloads)."""

    def __init__(self, message, code='unavailable'):
        super().__init__(message)
        self.code = code


class RecordError(RuntimeError):
    """An expected conflict or missing record in an account workflow."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def settings():
    from dotenv import dotenv_values
    values = {**dotenv_values(ROOT / '.env', interpolate=False), **os.environ}
    mode = str(values.get('KYC_DB_MODE', 'off')).strip().lower()
    if mode not in {'off', 'mysql'}:
        raise DatabaseError('KYC_DB_MODE must be off or mysql.', 'invalid_configuration')
    return mode, values


def enabled():
    return settings()[0] == 'mysql'


def connect():
    mode, values = settings()
    if mode != 'mysql':
        raise DatabaseError('This operation requires MySQL. Configure KYC_DB_MODE=mysql.', 'disabled')
    try:
        import mysql.connector
    except Exception as exc:
        LOG.error('MySQL Connector/Python import failed (%s)', type(exc).__name__)
        raise DatabaseError(
            'MySQL Connector/Python could not be imported. Check the installed package and Python SSL support.',
            'connector_unavailable',
        ) from None
    try:
        host = values.get('KYC_DB_HOST', '127.0.0.1')
        if host not in {'127.0.0.1', 'localhost', '::1'}:
            raise DatabaseError('This development configuration supports local MySQL only.', 'invalid_configuration')
        user = values.get('KYC_DB_USER')
        password = values.get('KYC_DB_PASSWORD')
        if not user or user.lower() == 'root' or not password:
            raise DatabaseError('Configure a non-root MySQL user and password in .env.', 'invalid_credentials')
        return mysql.connector.connect(host=host, port=int(values.get('KYC_DB_PORT', '3306')),
            user=user, password=password, database=values.get('KYC_DB_NAME', 'kyc_db'),
            charset='utf8mb4', autocommit=False, use_pure=True, connection_timeout=5,
            read_timeout=15, write_timeout=15, time_zone='+00:00')
    except DatabaseError:
        raise
    except Exception as exc:
        errno = getattr(exc, 'errno', None)
        LOG.warning('MySQL connection failed (%s, errno=%s)', type(exc).__name__, errno)
        if errno in {1045, 1698}:
            raise DatabaseError('MySQL rejected the configured credentials.', 'invalid_credentials') from None
        if errno == 1049:
            raise DatabaseError('The configured MySQL database does not exist.', 'missing_database') from None
        if errno == 1044:
            raise DatabaseError('The configured MySQL user lacks access to the database.', 'insufficient_privileges') from None
        raise DatabaseError('Cannot connect to MySQL. Check that the local server is running.', 'unavailable') from None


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
        if isinstance(exc, (DatabaseError, RecordError)):
            raise
        errno = getattr(exc, 'errno', None)
        LOG.warning('MySQL operation failed (%s, errno=%s)', type(exc).__name__, errno)
        if errno in {1054, 1146}:
            raise DatabaseError('MySQL schema is incomplete. Run python -m database migrate or init.', 'missing_tables') from None
        if errno in {1044, 1142, 1143, 1227}:
            raise DatabaseError('MySQL user lacks a required privilege. See MYSQL_SETUP.md.', 'insufficient_privileges') from None
        raise DatabaseError('MySQL operation failed.', 'operation_failed') from None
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
        raise DatabaseError('Database dataset import is missing or differs from the application CSV.', 'dataset_mismatch')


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
            raise DatabaseError('Invalid MySQL catalogue payload.', 'dataset_mismatch') from None
        if not isinstance(obj, dict):
            raise DatabaseError('Invalid MySQL catalogue payload.', 'dataset_mismatch')
        if any(obj.get(key) != value for key, value in zip(('plant_id','common_name','scientific_name','category','confidence'), (plant_id,name,scientific,category,confidence))):
            raise DatabaseError('Database plant index differs from the application catalogue.', 'dataset_mismatch')
        actual.append(obj)
    if actual != expected:
        raise DatabaseError('MySQL catalogue differs from the trained catalogue.', 'dataset_mismatch')
    df = pd.DataFrame(actual, columns=expected_df.columns)
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors='raise')
    return df


def schema_version(cur):
    """An unversioned database can keep serving existing guest predictions."""
    cur.execute(
        "SELECT COUNT(*) FROM information_schema.tables "
        "WHERE table_schema=DATABASE() AND table_name='schema_migrations'"
    )
    if cur.fetchone() != (1,):
        return 0
    cur.execute('SELECT COALESCE(MAX(version),0) FROM schema_migrations')
    return cur.fetchone()[0]


def workspace_schema_ready(cur):
    return schema_version(cur) >= 2


def require_workspace(cur):
    if not workspace_schema_ready(cur):
        raise DatabaseError('Account features require MySQL schema version 2. See MYSQL_SETUP.md.', 'migration_required')


def lock_prediction_author(cur, user_id):
    # Take the user lock before the session lock, in the same order as deactivation.
    cur.execute('SELECT active FROM users WHERE user_id=%s FOR SHARE', (user_id,))
    user = cur.fetchone()
    if user and user[0]:
        cur.execute(
            'SELECT user_id FROM auth_sessions WHERE token_hash=%s AND user_id=%s AND expires_at > UTC_TIMESTAMP() FOR SHARE',
            (prediction_session_hash.get(), user_id),
        )
        if cur.fetchone():
            return
    raise RecordError(401, 'Session expired or access changed. Sign in again.')


def save_prediction(module, action, model, inputs, result):
    if not enabled():
        return
    with transaction() as cur:
        version = schema_version(cur)
        workspace_ready = version >= 2
        user_id = prediction_user.get()
        if user_id is not None:
            if not workspace_ready:
                raise DatabaseError('Account features require MySQL schema version 2. See MYSQL_SETUP.md.', 'migration_required')
            lock_prediction_author(cur, user_id)
        cur.execute('INSERT INTO prediction_history (module_name, action_name, model_name, inputs, result) VALUES (%s,%s,%s,%s,%s)',
                    (module, action, model, dumps(inputs), dumps(result)))
        prediction_id = cur.lastrowid
        if not workspace_ready:
            return
        if user_id is not None:
            cur.execute('INSERT INTO user_predictions (prediction_id, user_id) VALUES (%s,%s)',
                        (prediction_id, user_id))
        if action == 'robustness':
            trials = result.get('valid_trials', result.get('trials', inputs.get('trials')))
            cur.execute(
                'INSERT INTO robustness_results '
                '(prediction_id, trials, top1_retention) VALUES (%s,%s,%s)',
                (prediction_id, trials, result.get('top1_retention')),
            )
            sensitivity = result.get('sensitivity', [])
            if version >= 3 and sensitivity:
                cur.executemany(
                    'INSERT INTO sensitivity_results '
                    '(prediction_id,feature_name,low_value,high_value,low_crop,high_crop,probability_range_pp) '
                    'VALUES (%s,%s,%s,%s,%s,%s,%s)',
                    [(prediction_id, item['feature'], item['low']['value'], item['high']['value'],
                      item['low']['recommended_crop'], item['high']['recommended_crop'],
                      item['probability_range_pp']) for item in sensitivity],
                )
        else:
            ranked = result.get('top_predictions', []) if module == 'field' else result.get('matches', [])
            if ranked:
                label = 'crop' if module == 'field' else 'plant_id'
                score = 'probability' if module == 'field' else 'score'
                cur.executemany(
                    'INSERT INTO recommendation_results '
                    '(prediction_id, rank_position, recommendation_key, model_score) VALUES (%s,%s,%s,%s)',
                    [(prediction_id, rank, item[label],
                      item[score] / 100 if module == 'field' else item[score])
                     for rank, item in enumerate(ranked, 1)],
                )


def health():
    if not enabled():
        return {'status':'disabled','mode':'off'}
    from kyc_core import DATA, load_catalogue
    from field_crop.train import DATA as FIELD_DATA
    import pandas as pd
    garden = load_catalogue()
    active_catalogue(garden, digest(DATA))
    with transaction() as cur:
        expected_count = len(pd.read_csv(FIELD_DATA))
        verify_import(cur, 'field', digest(FIELD_DATA), expected_count)
        cur.execute('SELECT COUNT(*) FROM field_crop_samples')
        count = cur.fetchone()[0]
        if count != expected_count:
            raise DatabaseError('Field dataset row count differs from the application CSV.', 'dataset_mismatch')
        # Verify the history table exists without exposing history data.
        cur.execute('SELECT prediction_id FROM prediction_history LIMIT 1')
        cur.fetchall()
    return {'status':'connected','mode':'mysql','plants':len(garden),'field_samples':count}
