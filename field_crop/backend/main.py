"""Compatibility exports for the field API's former module path.

The integrated FastAPI application is ``main:app``. This module intentionally
does not create a separate FastAPI application.
"""
from api.field import CropInput, META, MODEL, MODEL_NAME, health, home, metadata, predict_crop, router

# Keep the former import available with the selected serving model.
models = {MODEL_NAME: MODEL}

__all__ = ['CropInput', 'META', 'health', 'home', 'metadata', 'models', 'predict_crop', 'router']
