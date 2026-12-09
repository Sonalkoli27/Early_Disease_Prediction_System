import subprocess
import sys
import warnings
from functools import lru_cache, wraps

import joblib
import pandas as pd
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, render
from sklearn.exceptions import InconsistentVersionWarning

from prediction.models import PredictionRecord
from .forms import BreastCancerForm, DiabetesForm, HeartForm, KidneyDiseaseForm
from .models import PatientProfile
from .samples import SAMPLES


def patient_required(view_func):
    """Only logged-in patients can submit health data."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'patient':
            return HttpResponseForbidden('Only patients can submit predictions.')
        return view_func(request, *args, **kwargs)
    return wrapper


def _retrain(disease):
    """Re-run the project's own training script so the .pkl files match the installed library versions."""
    script = settings.BASE_DIR / 'ml_training' / f'train_{disease}.py'
    result = subprocess.run([sys.executable, '-W', 'ignore', str(script)], cwd=settings.BASE_DIR,
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f'Could not retrain the {disease} model:\n{result.stderr[-800:]}')


def _load_pickles(disease):
    folder = settings.BASE_DIR / 'ml_models'
    with warnings.catch_warnings():
        # A model pickled by another scikit-learn / XGBoost version can load but predict wrongly, so treat
        # that warning as a failure and rebuild the model instead of trusting it.
        warnings.simplefilter('error', InconsistentVersionWarning)
        warnings.filterwarnings('ignore', message='.*serialized model.*')
        return joblib.load(folder / f'{disease}_model.pkl'), joblib.load(folder / f'{disease}_scaler.pkl')


@lru_cache(maxsize=None)
def load_model(disease):
    """Load the trained model and its scaler once and keep them in memory.

    If the saved files cannot be loaded on this computer (different scikit-learn / XGBoost / Python
    version, missing or damaged file) they are rebuilt automatically from the datasets (a few seconds).
    """
    try:
        return _load_pickles(disease)
    except Exception:
        _retrain(disease)
        return _load_pickles(disease)


def classify(disease, values):
    """Run the trained classifier. Returns (label, confidence %) for the predicted class."""
    model, scaler = load_model(disease)
    # The scaler was fitted on a DataFrame, so give it the same named columns.
    frame = pd.DataFrame([values], columns=list(scaler.feature_names_in_))
    scaled = scaler.transform(frame)
    label = int(model.predict(scaled)[0])
    probability = float(model.predict_proba(scaled)[0][label])
    return ('High Risk' if label == 1 else 'Low Risk'), round(probability * 100, 2)


# Everything that differs between the four checks lives here.
DISEASES = {
    'diabetes': {
        'form': DiabetesForm, 'title': 'Diabetes Risk Check',
        'intro': 'Only five inputs are requested: glucose, BMI, age, diastolic blood pressure and pregnancies. Use values from measured reports where possible.',
    },
    'heart': {
        'form': HeartForm, 'title': 'Heart Disease Risk Check',
        'intro': 'Enter seven selected heart disease measurements to run the screening check.',
    },
    'kidney': {
        'form': KidneyDiseaseForm, 'title': 'Chronic Kidney Disease Risk Check',
        'intro': 'Enter seven selected clinical and laboratory values for age, blood pressure, kidney function and hemoglobin.',
    },
    'breast_cancer': {
        'form': BreastCancerForm, 'title': 'Breast Cancer Risk Check',
        'intro': 'Enter six selected cell-nucleus measurements from a biopsy-image analysis report. These cannot be reliably estimated by looking at symptoms or entering height/weight.',
    },
}


def make_view(disease):
    config = DISEASES[disease]

    @login_required
    @patient_required
    def view(request):
        profile = get_object_or_404(PatientProfile, user=request.user)
        form_class = config['form']
        record = None

        if request.method == 'POST':
            form = form_class(request.POST)
            if form.is_valid():
                values = [form.cleaned_data[name] for name in form_class.FEATURES]
                label, confidence = classify(disease, values)
                record = PredictionRecord.objects.create(
                    patient=profile,
                    disease_type=disease,
                    input_data={name: form.cleaned_data[name] for name in form_class.FEATURES},
                    prediction_result=label,
                    confidence_score=confidence,
                )
        else:
            initial = {}
            if 'age' in form_class.base_fields:
                initial['age'] = profile.age
            if 'sex' in form_class.base_fields:
                initial['sex'] = 1 if profile.gender == 'Male' else 0
            form = form_class(initial=initial)

        return render(request, 'patients/predict_form.html', {
            'form': form,
            'record': record,
            'profile': profile,
            'title': config['title'],
            'intro': config['intro'],
            'samples': SAMPLES[disease],
        })

    view.__name__ = f'{disease}_form_view'
    return view


diabetes_form_view = make_view('diabetes')
heart_form_view = make_view('heart')
kidney_form_view = make_view('kidney')
breast_cancer_form_view = make_view('breast_cancer')
