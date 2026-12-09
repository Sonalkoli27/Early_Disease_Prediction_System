"""Demo-only example rows drawn from the public datasets (not medical advice)."""
SAMPLES = {
    'diabetes': {
        'high': {'glucose': 162, 'bmi': 49.6, 'age': 26, 'blood_pressure': 76, 'pregnancies': 0},
        'low': {'glucose': 85, 'bmi': 26.6, 'age': 31, 'blood_pressure': 66, 'pregnancies': 1},
    },
    'heart': {
        'high': {'age': 51, 'cp': 0, 'trestbps': 140, 'chol': 298, 'thalach': 122, 'exang': 1, 'oldpeak': 4.2},
        'low': {'age': 39, 'cp': 2, 'trestbps': 94, 'chol': 199, 'thalach': 179, 'exang': 0, 'oldpeak': 0},
    },
    'kidney': {
        'high': {'age': 68, 'systolic_bp': 168, 'diastolic_bp': 104, 'serum_creatinine': 4.2, 'bun': 42, 'gfr': 28, 'hemoglobin': 10.2},
        'low': {'age': 38, 'systolic_bp': 112, 'diastolic_bp': 72, 'serum_creatinine': 0.9, 'bun': 14, 'gfr': 96, 'hemoglobin': 14.1},
    },
    'breast_cancer': {
        'high': {'radius_mean': 21.56, 'texture_mean': 22.39, 'perimeter_mean': 142, 'area_mean': 1479, 'concavity_mean': 0.2439, 'concave_points_mean': 0.1389},
        'low': {'radius_mean': 12.21, 'texture_mean': 14.09, 'perimeter_mean': 78.78, 'area_mean': 462, 'concavity_mean': 0.06839, 'concave_points_mean': 0.02534},
    },
}
