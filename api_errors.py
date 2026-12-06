"""HTTP responses that keep invalid inputs and SQL details out of errors."""
from collections import Counter
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from database.store import DatabaseError

_server_errors = Counter()
_server_errors_lock = Lock()


def record_server_error(status_code: int, code: str | None = None) -> None:
    with _server_errors_lock:
        _server_errors[code or f'http_{status_code}'] += 1


def recent_server_errors() -> dict[str, int]:
    """Aggregate by safe error code for the lifetime of this server process."""
    with _server_errors_lock:
        return dict(sorted(_server_errors.items()))


def register_database_error_handler(app: FastAPI) -> None:
    async def database_error(request: Request, exc: DatabaseError) -> JSONResponse:
        body = {'detail': str(exc)}
        if code := getattr(exc, 'code', None):
            body['code'] = code
            request.state.error_code = code
        return JSONResponse(status_code=503, content=body)

    app.add_exception_handler(DatabaseError, database_error)


def register_error_handlers(app: FastAPI) -> None:
    register_database_error_handler(app)

    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Extra-field locations contain names supplied by the caller.
        errors = []
        for error in exc.errors():
            safe = {key: error[key] for key in ('loc', 'msg', 'type') if key in error}
            if safe.get('type') == 'extra_forbidden':
                safe['loc'] = error['loc'][:-1]
            errors.append(safe)
        return JSONResponse(status_code=422, content={'detail': errors})

    app.add_exception_handler(RequestValidationError, validation_error)
