"""The integrated website and both recommendation APIs share one origin."""
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.accounts import prediction_session, router as accounts_router
from api.field import health as field_health, predict_crop, router as field_router
from api.garden import health as garden_health, router as garden_router
from api_errors import record_server_error, register_error_handlers
from database import store

WEB = Path(__file__).resolve().parent / 'web'
LOG = logging.getLogger('uvicorn.error')


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        state = await run_in_threadpool(store.health)
    except store.DatabaseError as exc:
        LOG.warning('KYC database check: %s', exc)
    else:
        LOG.info('KYC database check: %s (%s)', state['status'], state['mode'])
    yield


app = FastAPI(
    title='KYC | Know Your Crop',
    version='4.2.0',
    description='Field and home-garden recommendations, stability analysis and stakeholder tools.',
    lifespan=lifespan,
)
register_error_handlers(app)
app.mount('/assets', StaticFiles(directory=WEB), name='assets')
prediction_dependencies = [Depends(prediction_session)]
app.include_router(field_router, prefix='/api/field', tags=['Field crops'], dependencies=prediction_dependencies)
app.include_router(garden_router, prefix='/api/garden', tags=['Home garden'], dependencies=prediction_dependencies)
app.include_router(accounts_router, prefix='/api')


@app.middleware('http')
async def browser_headers(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception:
        record_server_error(500)
        raise
    if response.status_code >= 500:
        record_server_error(response.status_code, getattr(request.state, 'error_code', None))
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    if request.url.path in {'/', '/field-crops', '/home-garden', '/dashboard', '/api/garden/'}:
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; "
            "base-uri 'none'; form-action 'self'"
        )
    if request.url.path.startswith(('/api/', '/predict')) and request.url.path != '/api/garden/':
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/', include_in_schema=False)
def home():
    return FileResponse(WEB / 'index.html')


@app.get('/field-crops', include_in_schema=False)
def field_page():
    return FileResponse(WEB / 'field.html')


@app.get('/home-garden', include_in_schema=False)
def garden_page():
    return FileResponse(WEB / 'garden.html')


@app.get('/dashboard', include_in_schema=False)
def dashboard_page():
    return FileResponse(WEB / 'dashboard.html')


@app.api_route('/site.css', methods=['GET', 'HEAD'], include_in_schema=False)
def legacy_stylesheet():
    return FileResponse(WEB / 'site.css', media_type='text/css')


@app.api_route('/favicon.ico', methods=['GET', 'HEAD'], include_in_schema=False)
def favicon():
    return FileResponse(WEB / 'favicon.ico', media_type='image/x-icon')


@app.get('/api/database/health', tags=['Database'])
def database_health():
    return store.health()


@app.get('/health', tags=['Platform'])
def health():
    return {'status': 'ok', 'database': store.health(), 'field': field_health(), 'garden': garden_health()}


app.add_api_route('/predict', predict_crop, methods=['POST'], include_in_schema=False, dependencies=prediction_dependencies)
