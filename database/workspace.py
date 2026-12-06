"""Ownership-scoped user records, personal history and explicitly shared cases."""
import json

from database import store
from database.accounts import insert_unique


def require_row(row, name):
    if row is None:
        raise store.RecordError(404, f'{name} not found.')
    return row


def get_profile(user_id):
    with store.transaction() as cur:
        cur.execute('SELECT display_name,location,bio FROM user_profiles WHERE user_id=%s', (user_id,))
        row = cur.fetchone()
        return dict(zip(('display_name', 'location', 'bio'), row)) if row else None


def create_profile(user_id, values):
    with store.transaction() as cur:
        insert_unique(
            cur, 'INSERT INTO user_profiles (user_id,display_name,location,bio) VALUES (%s,%s,%s,%s)',
            (user_id, values['display_name'], values['location'], values['bio']), 'A user profile already exists.',
        )
    return values


def patch_profile(user_id, changes):
    with store.transaction() as cur:
        cur.execute('SELECT display_name,location,bio FROM user_profiles WHERE user_id=%s FOR UPDATE', (user_id,))
        row = require_row(cur.fetchone(), 'User profile')
        values = {**dict(zip(('display_name', 'location', 'bio'), row)), **changes}
        cur.execute('UPDATE user_profiles SET display_name=%s,location=%s,bio=%s WHERE user_id=%s',
                    (values['display_name'], values['location'], values['bio'], user_id))
    return values


def delete_profile(user_id):
    with store.transaction() as cur:
        cur.execute('DELETE FROM user_profiles WHERE user_id=%s', (user_id,))
        require_deleted(cur, 'User profile')


def require_deleted(cur, name):
    if cur.rowcount == 0:
        raise store.RecordError(404, f'{name} not found.')


def require_active_role(cur, user_id, role):
    cur.execute(
        'SELECT user_id FROM users WHERE user_id=%s AND active=TRUE AND role_code=%s FOR SHARE',
        (user_id, role),
    )
    if cur.fetchone() is None:
        raise store.RecordError(403, 'Access changed. Sign in again.')


SAVED_PROFILE_COLUMNS = 'profile_id,module_name,name,inputs,created_at,updated_at'


def saved_profile_row(row):
    ident, module, name, payload, created, updated = row
    return {'id': ident, 'module': module, 'name': name, 'inputs': json.loads(payload),
            'created_at': created, 'updated_at': updated}


def select_saved_profile(cur, user_id, profile_id, lock=False):
    query = f'SELECT {SAVED_PROFILE_COLUMNS} FROM saved_profiles WHERE user_id=%s AND profile_id=%s'
    cur.execute(query + (' FOR UPDATE' if lock else ''), (user_id, profile_id))
    return saved_profile_row(require_row(cur.fetchone(), 'Saved growing profile'))


def saved_profiles(user_id, module, limit, offset):
    query = f'SELECT {SAVED_PROFILE_COLUMNS} FROM saved_profiles WHERE user_id=%s'
    params = (user_id,)
    if module:
        query += ' AND module_name=%s'
        params += (module,)
    with store.transaction() as cur:
        cur.execute(query + ' ORDER BY profile_id DESC LIMIT %s OFFSET %s', (*params, limit, offset))
        return [saved_profile_row(row) for row in cur.fetchall()]


def get_saved_profile(user_id, profile_id):
    with store.transaction() as cur:
        return select_saved_profile(cur, user_id, profile_id)


def create_saved_profile(user_id, module, name, inputs):
    with store.transaction() as cur:
        insert_unique(
            cur, 'INSERT INTO saved_profiles (user_id,module_name,name,inputs) VALUES (%s,%s,%s,%s)',
            (user_id, module, name, store.dumps(inputs)), 'A growing profile already uses this name.',
        )
        return select_saved_profile(cur, user_id, cur.lastrowid)


def patch_saved_profile(user_id, profile_id, changes, validate_inputs):
    with store.transaction() as cur:
        row = select_saved_profile(cur, user_id, profile_id, lock=True)
        name = changes.get('name', row['name'])
        inputs = validate_inputs(row['module'], changes['inputs']) if 'inputs' in changes else row['inputs']
        insert_unique(
            cur, 'UPDATE saved_profiles SET name=%s,inputs=%s WHERE user_id=%s AND profile_id=%s',
            (name, store.dumps(inputs), user_id, profile_id), 'A growing profile already uses this name.',
        )
        return select_saved_profile(cur, user_id, profile_id)


def delete_saved_profile(user_id, profile_id):
    with store.transaction() as cur:
        cur.execute('DELETE FROM saved_profiles WHERE user_id=%s AND profile_id=%s', (user_id, profile_id))
        require_deleted(cur, 'Saved growing profile')


HISTORY_QUERY = (
    'SELECT p.prediction_id,p.module_name,p.action_name,p.model_name,p.inputs,p.result,p.created_at '
    'FROM user_predictions u JOIN prediction_history p ON p.prediction_id=u.prediction_id '
    'WHERE u.user_id=%s AND u.hidden_at IS NULL'
)


def history_row(row):
    ident, module, action, model, inputs, result, created = row
    return {'id': ident, 'module': module, 'action': action, 'model': model, 'inputs': json.loads(inputs),
            'result': json.loads(result), 'created_at': created}


def select_history(cur, user_id, prediction_id, lock=False):
    query = HISTORY_QUERY + ' AND u.prediction_id=%s'
    cur.execute(query + (' FOR UPDATE' if lock else ''), (user_id, prediction_id))
    return history_row(require_row(cur.fetchone(), 'Prediction'))


def history(user_id, module, limit, offset):
    query, params = HISTORY_QUERY, (user_id,)
    if module:
        query += ' AND p.module_name=%s'
        params += (module,)
    with store.transaction() as cur:
        cur.execute(query + ' ORDER BY u.prediction_id DESC LIMIT %s OFFSET %s', (*params, limit, offset))
        return [history_row(row) for row in cur.fetchall()]


def get_history(user_id, prediction_id):
    with store.transaction() as cur:
        return select_history(cur, user_id, prediction_id)


def hide_history(user_id, prediction_id):
    with store.transaction() as cur:
        cur.execute(
            'UPDATE user_predictions SET hidden_at=UTC_TIMESTAMP() '
            'WHERE user_id=%s AND prediction_id=%s AND hidden_at IS NULL',
            (user_id, prediction_id),
        )
        require_deleted(cur, 'Prediction')
        cur.execute('DELETE FROM shared_cases WHERE farmer_id=%s AND prediction_id=%s', (user_id, prediction_id))
        cur.execute('DELETE FROM saved_predictions WHERE user_id=%s AND prediction_id=%s', (user_id, prediction_id))


SAVED_PREDICTION_QUERY = (
    'SELECT s.saved_id,s.prediction_id,s.label,s.notes,p.module_name,p.action_name,s.created_at '
    'FROM saved_predictions s JOIN prediction_history p ON p.prediction_id=s.prediction_id WHERE s.user_id=%s'
)


def saved_prediction_row(row):
    return dict(zip(('id', 'prediction_id', 'label', 'notes', 'module', 'action', 'created_at'), row))


def select_saved_prediction(cur, user_id, saved_id, lock=False):
    query = SAVED_PREDICTION_QUERY + ' AND s.saved_id=%s'
    cur.execute(query + (' FOR UPDATE' if lock else ''), (user_id, saved_id))
    return saved_prediction_row(require_row(cur.fetchone(), 'Saved prediction'))


def saved_predictions(user_id, limit, offset):
    with store.transaction() as cur:
        cur.execute(SAVED_PREDICTION_QUERY + ' ORDER BY s.saved_id DESC LIMIT %s OFFSET %s', (user_id, limit, offset))
        return [saved_prediction_row(row) for row in cur.fetchall()]


def get_saved_prediction(user_id, saved_id):
    with store.transaction() as cur:
        return select_saved_prediction(cur, user_id, saved_id)


def create_saved_prediction(user_id, prediction_id, label, notes):
    with store.transaction() as cur:
        select_history(cur, user_id, prediction_id, lock=True)
        insert_unique(
            cur, 'INSERT INTO saved_predictions (user_id,prediction_id,label,notes) VALUES (%s,%s,%s,%s)',
            (user_id, prediction_id, label, notes), 'This prediction is already saved.',
        )
        return select_saved_prediction(cur, user_id, cur.lastrowid)


def patch_saved_prediction(user_id, saved_id, changes):
    with store.transaction() as cur:
        record = select_saved_prediction(cur, user_id, saved_id, lock=True)
        label, notes = changes.get('label', record['label']), changes.get('notes', record['notes'])
        cur.execute('UPDATE saved_predictions SET label=%s,notes=%s WHERE user_id=%s AND saved_id=%s',
                    (label, notes, user_id, saved_id))
        return {**record, 'label': label, 'notes': notes}


def delete_saved_prediction(user_id, saved_id):
    with store.transaction() as cur:
        cur.execute('DELETE FROM saved_predictions WHERE user_id=%s AND saved_id=%s', (user_id, saved_id))
        require_deleted(cur, 'Saved prediction')


FEEDBACK_QUERY = 'SELECT feedback_id,subject,message,created_at FROM stakeholder_feedback WHERE user_id=%s'


def feedback_row(row):
    return dict(zip(('id', 'subject', 'message', 'created_at'), row))


def select_feedback(cur, user_id, feedback_id, lock=False):
    query = FEEDBACK_QUERY + ' AND feedback_id=%s'
    cur.execute(query + (' FOR UPDATE' if lock else ''), (user_id, feedback_id))
    return feedback_row(require_row(cur.fetchone(), 'Feedback'))


def feedback_list(user_id, limit, offset):
    with store.transaction() as cur:
        cur.execute(FEEDBACK_QUERY + ' ORDER BY feedback_id DESC LIMIT %s OFFSET %s', (user_id, limit, offset))
        return [feedback_row(row) for row in cur.fetchall()]


def get_feedback(user_id, feedback_id):
    with store.transaction() as cur:
        return select_feedback(cur, user_id, feedback_id)


def create_feedback(user_id, subject, message):
    with store.transaction() as cur:
        cur.execute('INSERT INTO stakeholder_feedback (user_id,subject,message) VALUES (%s,%s,%s)',
                    (user_id, subject, message))
        return select_feedback(cur, user_id, cur.lastrowid)


def patch_feedback(user_id, feedback_id, changes):
    with store.transaction() as cur:
        record = select_feedback(cur, user_id, feedback_id, lock=True)
        subject, message = changes.get('subject', record['subject']), changes.get('message', record['message'])
        cur.execute('UPDATE stakeholder_feedback SET subject=%s,message=%s WHERE user_id=%s AND feedback_id=%s',
                    (subject, message, user_id, feedback_id))
        return {**record, 'subject': subject, 'message': message}


def delete_feedback(user_id, feedback_id):
    with store.transaction() as cur:
        cur.execute('DELETE FROM stakeholder_feedback WHERE user_id=%s AND feedback_id=%s', (user_id, feedback_id))
        require_deleted(cur, 'Feedback')


def officers(limit, offset):
    with store.transaction() as cur:
        cur.execute(
            "SELECT u.user_id,p.display_name FROM users u LEFT JOIN user_profiles p ON p.user_id=u.user_id "
            "WHERE u.active=TRUE AND u.role_code='extension_officer' ORDER BY u.user_id LIMIT %s OFFSET %s",
            (limit, offset),
        )
        return [{'id': ident, 'display_name': name or f'Extension officer {ident}'} for ident, name in cur.fetchall()]


CASE_COLUMNS = 'case_id,prediction_id,farmer_id,officer_id,created_at'
NOTES_QUERY = 'SELECT note_id,message,created_at,updated_at FROM advisory_notes WHERE case_id=%s'


def case_row(row):
    return dict(zip(('id', 'prediction_id', 'farmer_id', 'officer_id', 'created_at'), row))


def note_row(row):
    return dict(zip(('id', 'message', 'created_at', 'updated_at'), row))


def select_case(cur, user_id, role, case_id, lock=False):
    owner = 'farmer_id' if role == 'farmer' else 'officer_id'
    query = f'SELECT {CASE_COLUMNS} FROM shared_cases WHERE {owner}=%s AND case_id=%s'
    cur.execute(query + (' FOR UPDATE' if lock else ''), (user_id, case_id))
    return case_row(require_row(cur.fetchone(), 'Shared case'))


def shared_cases(user_id, role, limit, offset):
    owner = 'farmer_id' if role == 'farmer' else 'officer_id'
    with store.transaction() as cur:
        cur.execute(
            f'SELECT {CASE_COLUMNS} FROM shared_cases WHERE {owner}=%s ORDER BY case_id DESC LIMIT %s OFFSET %s',
            (user_id, limit, offset),
        )
        return [case_row(row) for row in cur.fetchall()]


def get_case(user_id, role, case_id):
    with store.transaction() as cur:
        case = select_case(cur, user_id, role, case_id)
        prediction = select_history(cur, case['farmer_id'], case['prediction_id'])
        cur.execute(NOTES_QUERY + ' ORDER BY note_id DESC LIMIT 100', (case_id,))
        return {**case, 'prediction': prediction, 'notes': [note_row(row) for row in cur.fetchall()]}


def create_case(farmer_id, prediction_id, officer_id):
    with store.transaction() as cur:
        require_active_role(cur, farmer_id, 'farmer')
        history = select_history(cur, farmer_id, prediction_id, lock=True)
        if history['module'] != 'field':
            raise store.RecordError(422, 'Only field predictions and field robustness results can be shared.')
        cur.execute(
            "SELECT user_id FROM users WHERE user_id=%s AND active=TRUE AND role_code='extension_officer' FOR SHARE",
            (officer_id,),
        )
        require_row(cur.fetchone(), 'Extension officer')
        insert_unique(
            cur, 'INSERT INTO shared_cases (farmer_id,prediction_id,officer_id) VALUES (%s,%s,%s)',
            (farmer_id, prediction_id, officer_id), 'This prediction is already shared with that officer.',
        )
        return select_case(cur, farmer_id, 'farmer', cur.lastrowid)


def delete_case(farmer_id, case_id):
    with store.transaction() as cur:
        require_active_role(cur, farmer_id, 'farmer')
        cur.execute('DELETE FROM shared_cases WHERE farmer_id=%s AND case_id=%s', (farmer_id, case_id))
        require_deleted(cur, 'Shared case')


def select_note(cur, case_id, note_id):
    cur.execute(NOTES_QUERY + ' AND note_id=%s', (case_id, note_id))
    return note_row(require_row(cur.fetchone(), 'Advisory note'))


def create_note(officer_id, case_id, message):
    with store.transaction() as cur:
        require_active_role(cur, officer_id, 'extension_officer')
        select_case(cur, officer_id, 'extension_officer', case_id, lock=True)
        cur.execute('INSERT INTO advisory_notes (case_id,message) VALUES (%s,%s)', (case_id, message))
        return select_note(cur, case_id, cur.lastrowid)


def patch_note(officer_id, case_id, note_id, message):
    with store.transaction() as cur:
        require_active_role(cur, officer_id, 'extension_officer')
        select_case(cur, officer_id, 'extension_officer', case_id, lock=True)
        cur.execute('UPDATE advisory_notes SET message=%s WHERE case_id=%s AND note_id=%s', (message, case_id, note_id))
        return select_note(cur, case_id, note_id)


def delete_note(officer_id, case_id, note_id):
    with store.transaction() as cur:
        require_active_role(cur, officer_id, 'extension_officer')
        select_case(cur, officer_id, 'extension_officer', case_id, lock=True)
        cur.execute('DELETE FROM advisory_notes WHERE case_id=%s AND note_id=%s', (case_id, note_id))
        require_deleted(cur, 'Advisory note')
