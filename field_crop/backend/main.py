"""Original field-crop prediction contract, with version-checked local artifacts."""
import hashlib, json, pickle
import pandas as pd
import numpy as np
import sklearn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from database import store
from field_crop.train import FEATURES, DATA, MODEL_DIR, FILENAMES

app = FastAPI(title='KYC Field Crop API',version='1.1.0')

if not (MODEL_DIR/'metadata.json').is_file():
    raise RuntimeError('Field artifacts missing. Run python -m field_crop.train using the project environment.')
META = json.loads((MODEL_DIR/'metadata.json').read_text(encoding='utf-8'))
if META['sklearn_version'] != sklearn.__version__ or META['features'] != FEATURES or META['dataset_sha256'] != hashlib.sha256(DATA.read_bytes()).hexdigest():
    raise RuntimeError('Field artifacts incompatible with environment or CSV. Run python -m field_crop.train.')
models={}
for name, filename in FILENAMES.items():
    with (MODEL_DIR/filename).open('rb') as f: models[name]=pickle.load(f)

class CropInput(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    N: float = Field(ge=0)
    P: float = Field(ge=0)
    K: float = Field(ge=0)
    temperature: float
    humidity: float = Field(ge=0,le=100)
    ph: float = Field(ge=0,le=14)
    rainfall: float = Field(ge=0)
    model_name: str = 'naive_bayes'

@app.exception_handler(store.DatabaseError)
async def database_error(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=503, content={'detail':str(exc)})

@app.get('/')
def home(): return {'message':'Crop Recommendation API is running!'}

@app.get('/health')
def health(): return {'status':'healthy','loaded_models':list(models)}

@app.get('/metadata')
def metadata(): return META

@app.post('/predict')
def predict_crop(data: CropInput):
    if data.model_name not in models:
        raise HTTPException(400,'Invalid model_name. Choose naive_bayes or random_forest.')
    model=models[data.model_name]
    x=pd.DataFrame([[getattr(data,k) for k in FEATURES]],columns=FEATURES)
    pred=str(model.predict(x)[0]); p=model.predict_proba(x)[0]
    indices=np.argsort(p)[::-1][:3]
    result = {'recommended_crop':pred,'prediction_probability':round(float(p[np.where(model.classes_==pred)[0][0]])*100,2),'selected_model':data.model_name,'top_predictions':[{'crop':str(model.classes_[i]),'probability':round(float(p[i])*100,2)} for i in indices]}
    store.save_prediction('field','predict',data.model_name,data.model_dump(mode='json'),result)
    return result
