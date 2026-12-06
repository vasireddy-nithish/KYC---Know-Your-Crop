"""Account, session, rate limit and administrator persistence."""
from dataclasses import dataclass
import hashlib
import hmac
import re
import secrets
from threading import BoundedSemaphore

from database import store


PUBLIC_ROLES = ('farmer', 'home_gardener')
ROLES = (*PUBLIC_ROLES, 'extension_officer', 'administrator')
SESSION_HOURS = 8
SESSION_SECONDS = SESSION_HOURS * 60 * 60
TOKEN_PATTERN = re.compile(r'[A-Za-z0-9_-]{43}', re.ASCII)
EMAIL_LOCAL = re.compile(r"[a-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64}", re.ASCII)
EMAIL_DOMAIN = re.compile(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', re.ASCII)
SCRYPT_N = 2 ** 17
HARD_HASH_SLOTS = BoundedSemaphore(2)
AUTH_FAILURE = 'Email or password is incorrect.'


@dataclass(frozen=True)
class Session:
    user_id: int
    email: str
    role: str
    csrf_hash: bytes

    def account(self):
        return {'id': self.user_id, 'email': self.email, 'role': self.role}


def normalized_email(value):
    email = value.strip().lower()
    local, separator, domain = email.partition('@')
    if (
        len(email) > 254 or not separator or not EMAIL_LOCAL.fullmatch(local)
        or local.startswith('.') or local.endswith('.') or '..' in local
        or not EMAIL_DOMAIN.fullmatch(domain)
    ):
        raise ValueError('Enter an email address with a valid domain.')
    return email


def secret_hash(value):
    return hashlib.sha256(value.encode('utf-8')).digest()


def derive_password(password, salt):
    if not HARD_HASH_SLOTS.acquire(blocking=False):
        raise store.RecordError(503, 'The sign-in service is busy. Try again in a moment.')
    try:
        return hashlib.scrypt(
            password.encode('utf-8'), salt=salt, n=SCRYPT_N, r=8, p=1,
            maxmem=256 * 1024 * 1024, dklen=32,
        )
    finally:
        HARD_HASH_SLOTS.release()


def hash_password(password):
    salt = secrets.token_bytes(16)
    return f'scrypt$1${salt.hex()}${derive_password(password, salt).hex()}'


def verify_password(password, encoded):
    salt = b'KYC dummy salt!!'
    expected = bytes(32)
    if encoded:
        algorithm, version, saved_salt, digest = encoded.split('$')
        if algorithm != 'scrypt' or version != '1':
            raise store.DatabaseError('Account password hash scheme is unsupported.', 'invalid_password_hash')
        salt = bytes.fromhex(saved_salt)
        expected = bytes.fromhex(digest)
    matches = hmac.compare_digest(derive_password(password, salt), expected)
    return bool(encoded and matches)


def insert_unique(cur, query, values, message):
    try:
        cur.execute(query, values)
    except Exception as exc:
        if getattr(exc, 'errno', None) == 1062:
            raise store.RecordError(409, message) from None
        raise


def rate_limit(action, source, email=None):
    checks = [(f'{action}:ip:{source}', 30 if action == 'login' else 10)]
    if email is not None:
        checks.append((f'{action}:email:{email}', 8))
    denied = False
    with store.transaction() as cur:
        store.require_workspace(cur)
        for key, limit in checks:
            fingerprint = secret_hash(key)
            cur.execute(
                'INSERT INTO auth_rate_limits (rate_key, window_started, attempts) VALUES (%s,UTC_TIMESTAMP(),0) '
                'ON DUPLICATE KEY UPDATE attempts=attempts',
                (fingerprint,),
            )
            cur.execute(
                'SELECT attempts, window_started <= UTC_TIMESTAMP() - INTERVAL 10 MINUTE '
                'FROM auth_rate_limits WHERE rate_key=%s FOR UPDATE',
                (fingerprint,),
            )
            attempts, expired = cur.fetchone()
            if expired:
                cur.execute(
                    'UPDATE auth_rate_limits SET window_started=UTC_TIMESTAMP(), attempts=1 WHERE rate_key=%s',
                    (fingerprint,),
                )
            elif attempts < limit:
                cur.execute('UPDATE auth_rate_limits SET attempts=attempts+1 WHERE rate_key=%s', (fingerprint,))
            else:
                denied = True
                break
    if denied:
        raise store.RecordError(429, 'Too many authentication attempts. Try again in 10 minutes.')


def start_session(cur, user_id, previous_token=None):
    if previous_token and TOKEN_PATTERN.fullmatch(previous_token):
        cur.execute('DELETE FROM auth_sessions WHERE token_hash=%s', (secret_hash(previous_token),))
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    cur.execute(
        'INSERT INTO auth_sessions (token_hash,user_id,csrf_hash,expires_at) '
        'VALUES (%s,%s,%s,UTC_TIMESTAMP() + INTERVAL %s HOUR)',
        (secret_hash(token), user_id, secret_hash(csrf), SESSION_HOURS),
    )
    return token, csrf


def register(email, password, role, previous_token=None):
    if role not in PUBLIC_ROLES:
        raise store.RecordError(403, 'This role requires administrator authorization.')
    encoded = hash_password(password)
    with store.transaction() as cur:
        store.require_workspace(cur)
        insert_unique(
            cur, 'INSERT INTO users (email,password_hash,role_code) VALUES (%s,%s,%s)',
            (email, encoded, role), 'An account with this email already exists.',
        )
        account = {'id': cur.lastrowid, 'email': email, 'role': role}
        return account, *start_session(cur, account['id'], previous_token)


def login(email, password, previous_token=None):
    with store.transaction() as cur:
        store.require_workspace(cur)
        cur.execute('SELECT user_id,password_hash,active FROM users WHERE email=%s', (email,))
        user = cur.fetchone()
    if not verify_password(password, user[1] if user else None) or not user[2]:
        raise store.RecordError(401, AUTH_FAILURE)
    with store.transaction() as cur:
        cur.execute('SELECT role_code FROM users WHERE user_id=%s AND active=TRUE AND password_hash=%s FOR UPDATE',
                    (user[0], user[1]))
        authorized = cur.fetchone()
        if not authorized:
            raise store.RecordError(401, AUTH_FAILURE)
        account = {'id': user[0], 'email': email, 'role': authorized[0]}
        return account, *start_session(cur, user[0], previous_token)


def get_session(token):
    if not token or TOKEN_PATTERN.fullmatch(token) is None or not store.enabled():
        return None
    with store.transaction() as cur:
        store.require_workspace(cur)
        cur.execute(
            'SELECT u.user_id,u.email,u.role_code,s.csrf_hash FROM auth_sessions s '
            'JOIN users u ON u.user_id=s.user_id '
            'WHERE s.token_hash=%s AND s.expires_at > UTC_TIMESTAMP() AND u.active=TRUE',
            (secret_hash(token),),
        )
        row = cur.fetchone()
    return Session(*row) if row else None


def revoke_session(token):
    if token and TOKEN_PATTERN.fullmatch(token):
        with store.transaction() as cur:
            cur.execute('DELETE FROM auth_sessions WHERE token_hash=%s', (secret_hash(token),))


def auth_status():
    if not store.enabled():
        return {'status': 'disabled'}
    with store.transaction() as cur:
        return {'status': 'ready' if store.workspace_schema_ready(cur) else 'migration_required'}


def list_users(limit, offset):
    with store.transaction() as cur:
        cur.execute(
            'SELECT user_id,email,role_code,active,created_at FROM users ORDER BY user_id LIMIT %s OFFSET %s',
            (limit, offset),
        )
        return [account_admin_row(row) for row in cur.fetchall()]


def account_admin_row(row):
    user_id, email, role, active, created = row
    return {'id': user_id, 'email': email, 'role': role, 'active': bool(active), 'created_at': created}


def update_user(actor_id, user_id, role, active):
    if actor_id == user_id:
        raise store.RecordError(403, 'Administrators cannot change their own access.')
    with store.transaction() as cur:
        cur.execute(
            "SELECT user_id FROM users WHERE role_code='administrator' AND active=TRUE ORDER BY user_id FOR UPDATE"
        )
        if (actor_id,) not in cur.fetchall():
            raise store.RecordError(403, 'Administrator access is required.')
        cur.execute('SELECT user_id,email,role_code,active,created_at FROM users WHERE user_id=%s FOR UPDATE', (user_id,))
        row = cur.fetchone()
        if not row:
            raise store.RecordError(404, 'Account not found.')
        current = account_admin_row(row)
        role = current['role'] if role is None else role
        active = current['active'] if active is None else active
        if role != current['role'] or active != current['active']:
            cur.execute('UPDATE users SET role_code=%s,active=%s WHERE user_id=%s', (role, active, user_id))
            cur.execute('DELETE FROM auth_sessions WHERE user_id=%s', (user_id,))
        return {**current, 'role': role, 'active': active}


def promote_admin(email):
    email = normalized_email(email)
    with store.transaction() as cur:
        store.require_workspace(cur)
        cur.execute('SELECT user_id FROM users WHERE email=%s AND active=TRUE FOR UPDATE', (email,))
        row = cur.fetchone()
        if not row:
            raise store.RecordError(404, 'An active account with this email is required.')
        cur.execute("UPDATE users SET role_code='administrator' WHERE user_id=%s", row)
        cur.execute('DELETE FROM auth_sessions WHERE user_id=%s', row)
        return {'status': 'updated', 'role': 'administrator', 'id': row[0]}


def admin_overview():
    with store.transaction() as cur:
        cur.execute('SELECT module_name,action_name,COUNT(*) FROM prediction_history GROUP BY module_name,action_name')
        usage = [{'module': module, 'action': action, 'count': count} for module, action, count in cur.fetchall()]
        cur.execute('SELECT dataset_name,source_sha256,row_count,imported_at FROM dataset_imports ORDER BY dataset_name')
        datasets = [{'name': name, 'sha256': sha, 'row_count': count, 'imported_at': imported}
                    for name, sha, count, imported in cur.fetchall()]
        cur.execute('SELECT role_code,COUNT(*) FROM users WHERE active=TRUE GROUP BY role_code')
        accounts = {role: count for role, count in cur.fetchall()}
    return {'database': store.health(), 'usage': usage, 'dataset_imports': datasets, 'active_accounts': accounts}
