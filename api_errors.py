"""HTTP responses that keep invalid inputs and SQL details out of errors."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from database.store import DatabaseError


def register_error_handlers(app: FastAPI) -> None:
    async def database_error(request: Request, exc: DatabaseError) -> JSONResponse:
        body = {'detail': str(exc), 'code': exc.code}
        return JSONResponse(status_code=503, content=body)

    app.add_exception_handler(DatabaseError, database_error)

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
