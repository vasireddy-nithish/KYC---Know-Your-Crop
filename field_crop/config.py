"""Shared field measurements and artifact paths for training and serving."""
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'Crop_recommendation.csv'
MODEL_DIR = ROOT / 'backend' / 'models'
RESULTS = ROOT.parent / 'results'
COMPARISON_PATH = RESULTS / 'field_crop_model_comparison.csv'
MODEL_FILE = 'serving_bundle.pkl'
ARTIFACT_VERSION = 2
SEED = 42

# Broad application guardrails. The CSV does not document a nutrient unit
# conversion or a rainfall measurement period; use the same scale as the CSV.
PHYSICAL_RANGES = {
    'N': (0, 1000),
    'P': (0, 1000),
    'K': (0, 1000),
    'temperature': (-60, 65),
    'humidity': (0, 100),
    'ph': (0, 14),
    'rainfall': (0, 12000),
}
FEATURES = list(PHYSICAL_RANGES)
FEATURE_NAMES = {
    'N': 'Nitrogen', 'P': 'Phosphorus', 'K': 'Potassium',
    'temperature': 'Temperature', 'humidity': 'Humidity',
    'ph': 'Soil pH', 'rainfall': 'Rainfall',
}
FEATURE_UNITS = {
    'N': 'source scale', 'P': 'source scale', 'K': 'source scale',
    'temperature': '°C', 'humidity': '%', 'ph': 'pH', 'rainfall': 'mm',
}


def physical_ranges():
    return {
        feature: {'minimum': lower, 'maximum': upper, 'unit': FEATURE_UNITS[feature]}
        for feature, (lower, upper) in PHYSICAL_RANGES.items()
    }
