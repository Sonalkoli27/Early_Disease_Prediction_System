"""Compact prediction forms using only the selected features used to train each model.

The selected inputs are still clinical/laboratory measurements; they are not substitutes
for missing tests or a clinical examination.
"""
from django import forms


def _num(label, min_value=None, max_value=None, step='any', help_text='', integer=False):
    kwargs = {
        'label': label, 'min_value': min_value, 'max_value': max_value,
        'help_text': help_text,
        'widget': forms.NumberInput(attrs={'class': 'form-control', 'step': '1' if integer else step}),
    }
    return forms.IntegerField(**kwargs) if integer else forms.FloatField(**kwargs)


def _choice(label, choices, help_text=''):
    return forms.TypedChoiceField(
        label=label, choices=choices, coerce=int, help_text=help_text,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


class DiabetesForm(forms.Form):
    glucose = _num('Glucose (mg/dL)', 20, 400, help_text='Blood glucose measurement from a test report.')
    bmi = _num('BMI (kg/m²)', 10, 70, help_text='Calculate from measured height and weight.')
    age = _num('Age (years)', 1, 120, integer=True)
    blood_pressure = _num('Diastolic blood pressure (mmHg)', 20, 200, help_text='Use the lower BP number, e.g. 80 from 120/80.')
    pregnancies = _num('Pregnancies', 0, 20, integer=True, help_text='Enter 0 if not applicable.')
    FEATURES = ['glucose', 'bmi', 'age', 'blood_pressure', 'pregnancies']


class HeartForm(forms.Form):
    age = _num('Age (years)', 1, 120, integer=True)
    cp = _choice('Chest pain type', [(0, 'Typical angina'), (1, 'Atypical angina'), (2, 'Non-anginal pain'), (3, 'Asymptomatic')], 'Use the coded category from a clinician assessment.')
    trestbps = _num('Resting blood pressure (mmHg)', 50, 250)
    chol = _num('Total cholesterol (mg/dL)', 80, 700)
    thalach = _num('Maximum heart rate (bpm)', 50, 250, help_text='Maximum heart rate recorded during an exercise test.')
    exang = _choice('Exercise-induced angina', [(0, 'No'), (1, 'Yes')])
    oldpeak = _num('ST depression (oldpeak)', 0, 10, help_text='Value from an exercise ECG report.')
    FEATURES = ['age', 'cp', 'trestbps', 'chol', 'thalach', 'exang', 'oldpeak']


class KidneyDiseaseForm(forms.Form):
    age = _num('Age (years)', 1, 120, integer=True)
    systolic_bp = _num('Systolic blood pressure (mmHg)', 50, 250)
    diastolic_bp = _num('Diastolic blood pressure (mmHg)', 20, 200)
    serum_creatinine = _num('Serum creatinine (mg/dL)', 0.1, 15)
    bun = _num('Blood urea nitrogen - BUN (mg/dL)', 1, 200)
    gfr = _num('Estimated GFR (mL/min/1.73m²)', 1, 200)
    hemoglobin = _num('Hemoglobin (g/dL)', 3, 25)
    FEATURES = ['age', 'systolic_bp', 'diastolic_bp', 'serum_creatinine', 'bun', 'gfr', 'hemoglobin']


class BreastCancerForm(forms.Form):
    radius_mean = _num('Mean radius (mm)', 0)
    texture_mean = _num('Mean texture', 0)
    perimeter_mean = _num('Mean perimeter (mm)', 0)
    area_mean = _num('Mean area (mm²)', 0)
    concavity_mean = _num('Mean concavity', 0, 1)
    concave_points_mean = _num('Mean concave points', 0, 1)
    FEATURES = ['radius_mean', 'texture_mean', 'perimeter_mean', 'area_mean', 'concavity_mean', 'concave_points_mean']
