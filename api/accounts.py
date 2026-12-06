"""Session authentication and the stakeholder workspace API."""
from collections.abc import AsyncIterator
from datetime import UTC, datetime
import hmac
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from fastapi.security import APIKeyCookie
from pydantic import (
    AfterValidator, BaseModel, ConfigDict, Field, SecretStr, StringConstraints, ValidationError,
    field_validator, model_validator,
)
from starlette.concurrency import run_in_threadpool

from api_errors import recent_server_errors
from database import accounts, store, workspace


SESSION_COOKIE = 'kyc_session'
CSRF_COOKIE = 'kyc_csrf'
CSRF_HEADER = 'X-CSRF-Token'
READ_METHODS = {'GET', 'HEAD', 'OPTIONS'}
MYSQL_UNSIGNED_MAX = 2 ** 64 - 1
cookie_scheme = APIKeyCookie(name=SESSION_COOKIE, scheme_name='KYC session cookie', auto_error=False)
Module = Literal['field', 'garden']
Role = Literal['farmer', 'home_gardener', 'extension_officer', 'administrator']
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Location = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
Bio = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
RecordId = Annotated[int, Path(gt=0, le=MYSQL_UNSIGNED_MAX)]
LinkId = Annotated[int, Field(gt=0, le=MYSQL_UNSIGNED_MAX)]
PageSize = Annotated[int, Query(ge=1, le=100)]
PageOffset = Annotated[int, Query(ge=0, le=MYSQL_UNSIGNED_MAX)]


class AccountRoute(APIRoute):
    """Convert expected workspace domain errors into HTTP responses."""

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def safe_handler(request):
            try:
                return await handler(request)
            except store.RecordError as exc:
                retry = {429: '600', 503: '2'}.get(exc.status)
                headers = {'Retry-After': retry} if retry else None
                raise HTTPException(exc.status, str(exc), headers=headers) from None

        return safe_handler


router = APIRouter(tags=['Stakeholder workspace'], route_class=AccountRoute)


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid')


class PatchInput(Input):
    @model_validator(mode='after')
    def changes_required(self):
        if not self.model_fields_set or any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError('Provide at least one field and omit fields you are keeping unchanged.')
        return self

    def changes(self):
        return self.model_dump(exclude_unset=True)


class Credentials(Input):
    email: Annotated[str, Field(max_length=254)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]

    @field_validator('email')
    @classmethod
    def validate_email(cls, email):
        return accounts.normalized_email(email)


class Registration(Credentials):
    password: Annotated[SecretStr, Field(min_length=12, max_length=128)]
    role: Literal['farmer', 'home_gardener']


class AccountResponse(BaseModel):
    id: int
    email: str
    role: Role


class UserProfile(Input):
    display_name: Name
    location: Location = ''
    bio: Bio = ''


class UserProfilePatch(PatchInput):
    display_name: Name | None = None
    location: Location | None = None
    bio: Bio | None = None


class SavedProfile(Input):
    module: Module
    name: Name
    inputs: dict


class SavedProfilePatch(PatchInput):
    name: Name | None = None
    inputs: dict | None = None


class SavedPrediction(Input):
    prediction_id: LinkId
    label: Name
    notes: Notes = ''


class SavedPredictionPatch(PatchInput):
    label: Name | None = None
    notes: Notes | None = None


class Feedback(Input):
    subject: Name
    message: Message


class FeedbackPatch(PatchInput):
    subject: Name | None = None
    message: Message | None = None


class CaseShare(Input):
    prediction_id: LinkId
    officer_id: LinkId


class AdvisoryNote(Input):
    message: Message


class AdminUpdate(PatchInput):
    role: Role | None = None
    active: bool | None = None


def timestamp_as_utc(value: datetime):
    return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)


Timestamp = Annotated[datetime, AfterValidator(timestamp_as_utc)]


class AuthStatusResponse(BaseModel):
    status: Literal['disabled', 'migration_required', 'ready']


class GrowingProfileResponse(SavedProfile):
    id: int
    created_at: Timestamp
    updated_at: Timestamp


class HistoryResponse(BaseModel):
    id: int
    module: Module
    action: str
    model: str
    inputs: dict
    result: dict
    created_at: Timestamp


class SavedPredictionResponse(SavedPrediction):
    id: int
    module: Module
    action: str
    created_at: Timestamp


class FeedbackResponse(Feedback):
    id: int
    created_at: Timestamp


class OfficerResponse(BaseModel):
    id: int
    display_name: str


class CaseResponse(CaseShare):
    id: int
    farmer_id: int
    created_at: Timestamp


class AdvisoryNoteResponse(AdvisoryNote):
    id: int
    created_at: Timestamp
    updated_at: Timestamp


class CaseDetailResponse(CaseResponse):
    prediction: HistoryResponse
    notes: list[AdvisoryNoteResponse]


class AccountAdminResponse(AccountResponse):
    active: bool
    created_at: Timestamp


class UsageSummary(BaseModel):
    module: Module
    action: str
    count: int


class DatasetImport(BaseModel):
    name: str
    sha256: str
    row_count: int
    imported_at: Timestamp


class AdminOverviewResponse(BaseModel):
    database: dict
    usage: list[UsageSummary]
    dataset_imports: list[DatasetImport]
    active_accounts: dict[Role, int]
    errors: dict[str, int]


def check_origin(request):
    origin = request.headers.get('origin')
    expected = f'{request.url.scheme}://{request.url.netloc}'
    if request.headers.get('sec-fetch-site') == 'cross-site' or (origin and origin.rstrip('/') != expected):
        raise HTTPException(403, 'Cross-origin account requests are blocked.')


def check_csrf(request, session):
    check_origin(request)
    header = request.headers.get(CSRF_HEADER, '')
    cookie = request.cookies.get(CSRF_COOKIE, '')
    if (
        not accounts.TOKEN_PATTERN.fullmatch(header)
        or not hmac.compare_digest(header.encode(), cookie.encode())
        or not hmac.compare_digest(accounts.secret_hash(header), session.csrf_hash)
    ):
        raise HTTPException(403, 'Missing or invalid CSRF token.')


def require_session(request: Request, token: Annotated[str | None, Depends(cookie_scheme)]) -> accounts.Session:
    session = accounts.get_session(token)
    if session is None:
        raise HTTPException(401, 'Sign in to use this feature.')
    if request.method not in READ_METHODS:
        check_csrf(request, session)
    return session


CurrentUser = Annotated[accounts.Session, Depends(require_session)]


def farmer(session: CurrentUser):
    if session.role != 'farmer':
        raise HTTPException(403, 'Farmer access is required.')
    return session


def officer(session: CurrentUser):
    if session.role != 'extension_officer':
        raise HTTPException(403, 'Extension officer access is required.')
    return session


def case_participant(session: CurrentUser):
    if session.role not in {'farmer', 'extension_officer'}:
        raise HTTPException(403, 'Farmer or extension officer access is required.')
    return session


def administrator(session: CurrentUser):
    if session.role != 'administrator':
        raise HTTPException(403, 'Administrator access is required.')
    return session


Farmer = Annotated[accounts.Session, Depends(farmer)]
Officer = Annotated[accounts.Session, Depends(officer)]
CaseParticipant = Annotated[accounts.Session, Depends(case_participant)]
Administrator = Annotated[accounts.Session, Depends(administrator)]


async def prediction_session(request: Request) -> AsyncIterator[None]:
    """Bind private history only for a valid session and CSRF-protected write."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token or request.method in READ_METHODS:
        yield
        return
    session = await run_in_threadpool(accounts.get_session, token)
    if session is None:
        raise HTTPException(401, 'Session expired. Sign in again or clear the session with sign out.')
    check_csrf(request, session)
    context = store.prediction_user.set(session.user_id)
    credentials = store.prediction_session_hash.set(accounts.secret_hash(token))
    try:
        yield
    except store.RecordError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    finally:
        store.prediction_session_hash.reset(credentials)
        store.prediction_user.reset(context)


def secure_cookie(request):
    _, configuration = store.settings()
    forced = configuration.get('KYC_COOKIE_SECURE', '').strip().lower() in {'1', 'true', 'yes'}
    return forced or request.url.scheme == 'https'


def set_cookies(request, response, token, csrf):
    secure = secure_cookie(request)
    common = {'max_age': accounts.SESSION_SECONDS, 'secure': secure, 'samesite': 'lax', 'path': '/'}
    response.set_cookie(SESSION_COOKIE, token, httponly=True, **common)
    response.set_cookie(CSRF_COOKIE, csrf, **common)
    response.headers['Cache-Control'] = 'no-store'


def clear_cookies(request, response):
    secure = secure_cookie(request)
    response.delete_cookie(SESSION_COOKIE, path='/', secure=secure, httponly=True, samesite='lax')
    response.delete_cookie(CSRF_COOKIE, path='/', secure=secure, samesite='lax')
    response.headers['Cache-Control'] = 'no-store'


@router.get('/auth/status', response_model=AuthStatusResponse)
def status():
    return accounts.auth_status()


@router.post('/auth/register', status_code=201, response_model=AccountResponse)
def register(data: Registration, request: Request, response: Response):
    check_origin(request)
    accounts.rate_limit('register', request.client.host if request.client else 'unknown')
    account, token, csrf = accounts.register(
        data.email, data.password.get_secret_value(), data.role, request.cookies.get(SESSION_COOKIE),
    )
    set_cookies(request, response, token, csrf)
    return account


@router.post('/auth/login', response_model=AccountResponse)
def login(data: Credentials, request: Request, response: Response):
    check_origin(request)
    accounts.rate_limit('login', request.client.host if request.client else 'unknown', data.email)
    account, token, csrf = accounts.login(data.email, data.password.get_secret_value(), request.cookies.get(SESSION_COOKIE))
    set_cookies(request, response, token, csrf)
    return account


@router.get('/auth/me', response_model=AccountResponse)
def me(request: Request, response: Response, token: Annotated[str | None, Depends(cookie_scheme)]):
    session = accounts.get_session(token)
    if session is None:
        error = JSONResponse({'detail': 'Sign in to use this feature.'}, status_code=401)
        clear_cookies(request, error)
        return error
    response.headers['Cache-Control'] = 'no-store'
    return session.account()


@router.post('/auth/logout', status_code=204)
def logout(request: Request, token: Annotated[str | None, Depends(cookie_scheme)]):
    check_origin(request)
    session = accounts.get_session(token)
    if session:
        check_csrf(request, session)
        accounts.revoke_session(token)
    response = Response(status_code=204)
    clear_cookies(request, response)
    return response


@router.get('/profile', response_model=UserProfile | None)
def read_profile(session: CurrentUser):
    return workspace.get_profile(session.user_id)


@router.post('/profile', status_code=201, response_model=UserProfile)
def create_profile(data: UserProfile, session: CurrentUser):
    return workspace.create_profile(session.user_id, data.model_dump())


@router.patch('/profile', response_model=UserProfile)
def patch_profile(data: UserProfilePatch, session: CurrentUser):
    return workspace.patch_profile(session.user_id, data.changes())


@router.delete('/profile', status_code=204)
def delete_profile(session: CurrentUser):
    workspace.delete_profile(session.user_id)


def validate_growing_inputs(module, values):
    # Share the same measurement and geometry rules used by the prediction API.
    if module == 'field':
        from api.field import CropInput
        schema = CropInput
    else:
        from api.garden import Garden, PLANTS
        schema = Garden
    try:
        cleaned = schema.model_validate(values).model_dump(mode='json')
    except ValidationError as exc:
        error = exc.errors()[0]
        field = '.'.join(map(str, error['loc'])) or 'inputs'
        raise store.RecordError(422, f'{field}. {error["msg"]}') from None
    if module == 'garden' and cleaned['category'] != 'all' and cleaned['category'] not in set(PLANTS.category):
        raise store.RecordError(422, 'Unknown plant category.')
    unknown_fields = values.keys() - schema.model_fields.keys()
    if unknown_fields:
        raise store.RecordError(422, 'Growing conditions contain unknown measurement fields.')
    return cleaned


@router.get('/profiles', response_model=list[GrowingProfileResponse])
def growing_profiles(session: CurrentUser, module: Module | None = None, limit: PageSize = 50, offset: PageOffset = 0):
    return workspace.saved_profiles(session.user_id, module, limit, offset)


@router.get('/profiles/{profile_id}', response_model=GrowingProfileResponse)
def growing_profile(profile_id: RecordId, session: CurrentUser):
    return workspace.get_saved_profile(session.user_id, profile_id)


@router.post('/profiles', status_code=201, response_model=GrowingProfileResponse)
def create_growing_profile(data: SavedProfile, session: CurrentUser):
    inputs = validate_growing_inputs(data.module, data.inputs)
    return workspace.create_saved_profile(session.user_id, data.module, data.name, inputs)


@router.patch('/profiles/{profile_id}', response_model=GrowingProfileResponse)
def patch_growing_profile(profile_id: RecordId, data: SavedProfilePatch, session: CurrentUser):
    return workspace.patch_saved_profile(session.user_id, profile_id, data.changes(), validate_growing_inputs)


@router.delete('/profiles/{profile_id}', status_code=204)
def delete_growing_profile(profile_id: RecordId, session: CurrentUser):
    workspace.delete_saved_profile(session.user_id, profile_id)


@router.get('/history', response_model=list[HistoryResponse])
def personal_history(session: CurrentUser, module: Module | None = None, limit: PageSize = 50, offset: PageOffset = 0):
    return workspace.history(session.user_id, module, limit, offset)


@router.get('/history/{prediction_id}', response_model=HistoryResponse)
def read_history(prediction_id: RecordId, session: CurrentUser):
    return workspace.get_history(session.user_id, prediction_id)


@router.delete('/history/{prediction_id}', status_code=204)
def delete_history(prediction_id: RecordId, session: CurrentUser):
    workspace.hide_history(session.user_id, prediction_id)


@router.get('/saved-predictions', response_model=list[SavedPredictionResponse])
def saved_predictions(session: CurrentUser, limit: PageSize = 50, offset: PageOffset = 0):
    return workspace.saved_predictions(session.user_id, limit, offset)


@router.get('/saved-predictions/{saved_id}', response_model=SavedPredictionResponse)
def saved_prediction(saved_id: RecordId, session: CurrentUser):
    return workspace.get_saved_prediction(session.user_id, saved_id)


@router.post('/saved-predictions', status_code=201, response_model=SavedPredictionResponse)
def save_prediction(data: SavedPrediction, session: CurrentUser):
    return workspace.create_saved_prediction(session.user_id, data.prediction_id, data.label, data.notes)


@router.patch('/saved-predictions/{saved_id}', response_model=SavedPredictionResponse)
def patch_prediction(saved_id: RecordId, data: SavedPredictionPatch, session: CurrentUser):
    return workspace.patch_saved_prediction(session.user_id, saved_id, data.changes())


@router.delete('/saved-predictions/{saved_id}', status_code=204)
def unsave_prediction(saved_id: RecordId, session: CurrentUser):
    workspace.delete_saved_prediction(session.user_id, saved_id)


@router.get('/feedback', response_model=list[FeedbackResponse])
def feedback(session: CurrentUser, limit: PageSize = 50, offset: PageOffset = 0):
    return workspace.feedback_list(session.user_id, limit, offset)


@router.get('/feedback/{feedback_id}', response_model=FeedbackResponse)
def read_feedback(feedback_id: RecordId, session: CurrentUser):
    return workspace.get_feedback(session.user_id, feedback_id)


@router.post('/feedback', status_code=201, response_model=FeedbackResponse)
def create_feedback(data: Feedback, session: CurrentUser):
    return workspace.create_feedback(session.user_id, data.subject, data.message)


@router.patch('/feedback/{feedback_id}', response_model=FeedbackResponse)
def patch_feedback(feedback_id: RecordId, data: FeedbackPatch, session: CurrentUser):
    return workspace.patch_feedback(session.user_id, feedback_id, data.changes())


@router.delete('/feedback/{feedback_id}', status_code=204)
def delete_feedback(feedback_id: RecordId, session: CurrentUser):
    workspace.delete_feedback(session.user_id, feedback_id)


@router.get('/officers', response_model=list[OfficerResponse])
def active_officers(session: Farmer, limit: PageSize = 50, offset: PageOffset = 0):
    return workspace.officers(limit, offset)


@router.get('/cases', response_model=list[CaseResponse])
def cases(session: CaseParticipant, limit: PageSize = 50, offset: PageOffset = 0):
    return workspace.shared_cases(session.user_id, session.role, limit, offset)


@router.get('/cases/{case_id}', response_model=CaseDetailResponse)
def read_case(case_id: RecordId, session: CaseParticipant):
    return workspace.get_case(session.user_id, session.role, case_id)


@router.post('/cases', status_code=201, response_model=CaseResponse)
def share_case(data: CaseShare, session: Farmer):
    return workspace.create_case(session.user_id, data.prediction_id, data.officer_id)


@router.delete('/cases/{case_id}', status_code=204)
def revoke_case(case_id: RecordId, session: Farmer):
    workspace.delete_case(session.user_id, case_id)


@router.post('/cases/{case_id}/notes', status_code=201, response_model=AdvisoryNoteResponse)
def create_note(case_id: RecordId, data: AdvisoryNote, session: Officer):
    return workspace.create_note(session.user_id, case_id, data.message)


@router.patch('/cases/{case_id}/notes/{note_id}', response_model=AdvisoryNoteResponse)
def patch_note(case_id: RecordId, note_id: RecordId, data: AdvisoryNote, session: Officer):
    return workspace.patch_note(session.user_id, case_id, note_id, data.message)


@router.delete('/cases/{case_id}/notes/{note_id}', status_code=204)
def delete_note(case_id: RecordId, note_id: RecordId, session: Officer):
    workspace.delete_note(session.user_id, case_id, note_id)


@router.get('/admin/users', response_model=list[AccountAdminResponse])
def users(session: Administrator, limit: PageSize = 50, offset: PageOffset = 0):
    return accounts.list_users(limit, offset)


@router.patch('/admin/users/{user_id}', response_model=AccountAdminResponse)
def manage_user(user_id: RecordId, data: AdminUpdate, session: Administrator):
    return accounts.update_user(session.user_id, user_id, data.role, data.active)


@router.get('/admin/overview', response_model=AdminOverviewResponse)
def overview(session: Administrator):
    return {**accounts.admin_overview(), 'errors': recent_server_errors()}
