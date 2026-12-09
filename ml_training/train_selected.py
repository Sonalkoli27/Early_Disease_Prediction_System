"""Train compact-feature models used by the Django prediction forms."""
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, recall_score, precision_score, roc_auc_score
from sklearn.inspection import permutation_importance
import json
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[1]
CONFIG = {
    'diabetes': ('diabetes_cleaned.csv', ['Glucose', 'BMI', 'Age', 'BloodPressure', 'Pregnancies'], 'Outcome', 'rf'),
    'heart': ('heart_cleaned.csv', ['age', 'cp', 'trestbps', 'chol', 'thalach', 'exang', 'oldpeak'], 'target', 'lr'),
    'kidney': ('kidney_cleaned.csv', ['Age', 'SystolicBP', 'DiastolicBP', 'SerumCreatinine', 'BUNLevels', 'GFR', 'HemoglobinLevels'], 'Diagnosis', 'lr'),
    'breast_cancer': ('breast_cancer_cleaned.csv', ['radius_mean', 'texture_mean', 'perimeter_mean', 'area_mean', 'concavity_mean', 'concave points_mean'], 'diagnosis', 'svc'),
}

reports = {}
for disease, (filename, columns, target, algorithm) in CONFIG.items():
    df = pd.read_csv(ROOT / 'datasets' / filename).drop_duplicates()
    X = df[columns].copy()
    form_names = {
        'diabetes': ['glucose', 'bmi', 'age', 'blood_pressure', 'pregnancies'],
        'heart': ['age', 'cp', 'trestbps', 'chol', 'thalach', 'exang', 'oldpeak'],
        'kidney': ['age', 'systolic_bp', 'diastolic_bp', 'serum_creatinine', 'bun', 'gfr', 'hemoglobin'],
        'breast_cancer': ['radius_mean', 'texture_mean', 'perimeter_mean', 'area_mean', 'concavity_mean', 'concave_points_mean'],
    }
    X.columns = form_names[disease]
    y = df[target].astype(int)
    if disease == 'heart':
        y = 1 - y  # source dataset target=0 means heart disease; app label 1 means high risk
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    scaler = StandardScaler().fit(X_train)
    X_train_scaled, X_test_scaled = scaler.transform(X_train), scaler.transform(X_test)
    if algorithm == 'rf':
        model = RandomForestClassifier(n_estimators=300, random_state=42, class_weight='balanced')
    elif algorithm == 'lr':
        model = LogisticRegression(max_iter=2000, class_weight='balanced')
    else:
        model = SVC(C=1, probability=True, class_weight='balanced', random_state=42)
    model.fit(X_train_scaled, y_train)
    pred = model.predict(X_test_scaled)
    probabilities = model.predict_proba(X_test_scaled)[:, 1]
    importance = permutation_importance(model, X_test_scaled, y_test, n_repeats=10, random_state=42, scoring='f1')
    reports[disease] = {
        'model': {'rf': 'Random Forest', 'lr': 'Logistic Regression', 'svc': 'Support Vector Machine'}[algorithm],
        'accuracy': round(accuracy_score(y_test, pred) * 100, 2),
        'precision': round(precision_score(y_test, pred, zero_division=0) * 100, 2),
        'recall': round(recall_score(y_test, pred, zero_division=0) * 100, 2),
        'f1': round(f1_score(y_test, pred, zero_division=0) * 100, 2),
        'roc_auc': round(roc_auc_score(y_test, probabilities) * 100, 2),
        'dataset_size': len(df),
        'features': [{'feature': name, 'importance': round(max(0.0, float(value)) * 100, 2)} for name, value in zip(form_names[disease], importance.importances_mean)],
    }
    print(f"{disease}: {reports[disease]['model']} | accuracy={reports[disease]['accuracy']}%, F1={reports[disease]['f1']}%, recall={reports[disease]['recall']}%")
    joblib.dump(model, ROOT / 'ml_models' / f'{disease}_model.pkl')
    joblib.dump(scaler, ROOT / 'ml_models' / f'{disease}_scaler.pkl')

(ROOT / 'ml_models' / 'model_report.json').write_text(json.dumps(reports, indent=2), encoding='utf-8')
