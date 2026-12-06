"""Compatibility exports for the garden API's former module path.

The integrated FastAPI application is ``main:app``. This module intentionally
does not create a separate FastAPI application.
"""
from api.garden import (
    META,
    PIPELINE,
    PLANTS,
    SUPPORT,
    catalogue,
    health,
    home,
    metadata,
    plant,
    plants,
    rank,
    router,
    stability,
)

__all__ = [
    'META', 'PIPELINE', 'PLANTS', 'SUPPORT', 'catalogue', 'health', 'home',
    'metadata', 'plant', 'plants', 'rank', 'router', 'stability',
]
