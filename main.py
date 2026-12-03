"""One ASGI server and one origin for both KYC modules."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from database import store
from fastapi.staticfiles import StaticFiles
from backend.api import app as garden_api, health as garden_health
from field_crop.backend.main import app as field_api, health as field_health, predict_crop

ROOT=Path(__file__).resolve().parent
app=FastAPI(title='KYC | Know Your Crop',version='4.1.0',description='Field crop classification and experimental home garden recommendations, served independently through one website.')
app.mount('/assets',StaticFiles(directory=ROOT/'web'),name='assets')
app.include_router(field_api.router,prefix='/api/field',tags=['Field crops'])
app.include_router(garden_api.router,prefix='/api/garden',tags=['Home garden'])

@app.get('/',include_in_schema=False)
def home(): return FileResponse(ROOT/'web/index.html')

@app.get('/field-crops',include_in_schema=False)
def field_page(): return FileResponse(ROOT/'web/field.html')

@app.get('/home-garden',include_in_schema=False)
def garden_page(): return FileResponse(ROOT/'backend/index.html')

@app.exception_handler(store.DatabaseError)
async def database_error(request, exc):
    return JSONResponse(status_code=503, content={'detail':str(exc)})

@app.get('/api/database/health',tags=['Database'])
def database_health():
    return store.health()

@app.get('/health',tags=['Platform'])
def health():
    return {'status':'ok','field':field_health(),'garden':garden_health(),'database':store.health()}

# Retain the original field prediction endpoint for existing Postman requests.
app.add_api_route('/predict',predict_crop,methods=['POST'],include_in_schema=False)
