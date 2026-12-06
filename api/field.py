"""Serve the validated field-crop model and research diagnostics."""
import hashlib
import json
import pickle
from typing import Annotated, Literal

import sklearn
from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from database import store
from field_crop.analysis import prediction, robustness
from field_crop.config import ARTIFACT_VERSION, DATA, FEATURES, MODEL_DIR, MODEL_FILE, PHYSICAL_RANGES


router = APIRouter()


def load_artifacts():
    """Load the local, training-generated bundle after integrity checks."""
    try:
        metadata = json.loads((MODEL_DIR / 'metadata.json').read_text(encoding='utf-8'))
        bundle = (MODEL_DIR / MODEL_FILE).read_bytes()
        if (
            metadata['artifact_version'] != ARTIFACT_VERSION
            or metadata['model_file'] != MODEL_FILE
            or metadata['sklearn_version'] != sklearn.__version__
            or metadata['features'] != FEATURES
            or metadata['dataset_sha256'] != hashlib.sha256(DATA.read_bytes()).hexdigest()
            or metadata['model_sha256'] != hashlib.sha256(bundle).hexdigest()
            or [row['model'] for row in metadata['metrics'] if row['selected']] != [metadata['selected_model']]
        ):
            raise ValueError('Field artifact metadata failed integrity checks.')
        artifact = pickle.loads(bundle)
        model, support = artifact['model'], artifact['support']
        if list(model.classes_) != metadata['classes'] or list(model.feature_names_in_) != FEATURES:
            raise ValueError('Field classifier shape differs from its metadata.')
        return metadata, model, support
    except (OSError, KeyError, AttributeError, TypeError, ValueError, ImportError, EOFError, pickle.UnpicklingError) as exc:
        raise RuntimeError('Field artifacts are missing or incompatible. Run python -m field_crop.train in the project environment.') from exc


META, MODEL, SUPPORT = load_artifacts()
MODEL_NAME = META['selected_model']


def measurement(feature):
    lower, upper = PHYSICAL_RANGES[feature]
    return Field(ge=lower, le=upper)


class CropInput(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    N: float = measurement('N')
    P: float = measurement('P')
    K: float = measurement('K')
    temperature: float = measurement('temperature')
    humidity: float = measurement('humidity')
    ph: float = measurement('ph')
    rainfall: float = measurement('rainfall')

    @field_validator(*FEATURES, mode='before')
    @classmethod
    def reject_boolean_measurements(cls, value):
        if isinstance(value, bool):
            raise ValueError('Enter a numeric measurement.')
        return value


class RobustnessInput(CropInput):
    perturbations: dict[str, Annotated[float, Field(ge=0, strict=True)]] = Field(
        default_factory=dict, description='Override selected absolute half-widths. Use zero to keep a measurement fixed.'
    )
    mode: Literal['simultaneous', 'individual'] = 'simultaneous'

    @field_validator('perturbations', mode='before')
    @classmethod
    def validate_perturbation_names(cls, values):
        if isinstance(values, dict) and any(feature not in FEATURES for feature in values):
            raise ValueError('Unknown perturbation feature. Use N, P, K, temperature, humidity, ph, or rainfall.')
        return values

    @field_validator('perturbations')
    @classmethod
    def validate_perturbations(cls, values):
        for feature, value in values.items():
            limit = META['perturbation']['max_half_widths'][feature]
            if value > limit:
                raise ValueError(f'{feature} perturbation half-width must be at most {limit}.')
        return values


class RankedCrop(BaseModel):
    crop: str
    probability: float


class OutsideRange(BaseModel):
    feature: str
    value: float
    minimum: float
    maximum: float


class TrainingSupport(BaseModel):
    status: Literal['supported', 'low_support']
    outside_dataset_ranges: list[OutsideRange]
    unusual_combination: bool
    nearest_neighbor_distance: float
    distance_threshold: float


class LocalFeature(BaseModel):
    feature: str
    original_value: float
    reference_value: float
    probability_delta_pp: float
    reference_support: Literal['supported', 'low_support']


class LocalExplanation(BaseModel):
    method: str
    features: list[LocalFeature]


class CropPrediction(BaseModel):
    recommended_crop: str
    prediction_probability: float
    probability_label: str
    selected_model: str
    top_predictions: list[RankedCrop]
    training_support: TrainingSupport
    warnings: list[str]
    local_explanation: LocalExplanation


class ScoreVariation(BaseModel):
    mean: float
    std: float
    min: float
    max: float


class SensitivityMeasurement(BaseModel):
    value: float
    recommended_crop: str
    top_predictions: list[RankedCrop]
    baseline_crop_probability: float
    training_support: Literal['supported', 'low_support']


class FeatureSensitivity(BaseModel):
    feature: str
    low: SensitivityMeasurement
    high: SensitivityMeasurement
    probability_range_pp: float
    measurements: list[SensitivityMeasurement]


class RobustnessResponse(BaseModel):
    baseline: CropPrediction
    trials: int
    seed: int
    mode: Literal['simultaneous', 'individual']
    perturbations: dict[str, float]
    top1_retention: float
    top3_retention: float
    top3_overlap_mean: float
    switch_rate: float
    crop_switching_frequency: dict[str, float]
    probability_variation: ScoreVariation
    support_retention: float
    stability: Literal['stable', 'sensitive', 'unstable']
    warnings: list[str]
    sensitivity: list[FeatureSensitivity]


@router.get('/')
def home():
    return {'message': 'Crop Recommendation API is running!'}


@router.get('/health')
def health():
    return {'status': 'healthy', 'loaded_models': [MODEL_NAME]}


@router.get('/metadata')
def metadata():
    """Read classifier selection, validation metrics and global feature importance."""
    return META


@router.post('/predict', response_model=CropPrediction)
def predict_crop(data: CropInput):
    """Rank crops and explain the leading model score and data coverage."""
    values = data.model_dump(mode='json')
    result = prediction(MODEL, SUPPORT, MODEL_NAME, values)
    store.save_prediction('field', 'predict', MODEL_NAME, values, result)
    return result


@router.post('/robustness', response_model=RobustnessResponse)
def analyze_robustness(
    data: RobustnessInput,
    trials: Annotated[int, Query(ge=2, le=500)] = 100,
    seed: Annotated[int, Query(ge=0, le=4294967295)] = 42,
):
    """Measure how often crop rankings change across seeded perturbation trials."""
    values = data.model_dump(mode='json', include=set(FEATURES))
    widths = {**META['perturbation']['default_half_widths'], **data.perturbations}
    result = robustness(MODEL, SUPPORT, MODEL_NAME, values, widths, trials, seed, data.mode)
    inputs = {**values, 'mode': data.mode, 'trials': trials, 'seed': seed, 'perturbations': widths}
    store.save_prediction('field', 'robustness', MODEL_NAME, inputs, result)
    return result
