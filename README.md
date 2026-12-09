# Early Disease Prediction and Classification System

## Overview

This project is a Django-based, role-based health screening application. It uses machine-learning models to help users perform educational screening for:

- Diabetes
- Heart disease
- Chronic kidney disease
- Breast cancer

The project includes patient registration, role-based dashboards, prediction history, doctor selection, appointment booking, PDF report generation, model performance reports and a local health-information assistant.

> **Medical disclaimer:** This project is for academic and demonstration purposes only. It does not provide a medical diagnosis, treatment advice or a clinically validated probability. Always consult a qualified healthcare professional for actual health concerns.

## Software and system requirements

### Required software

- Windows 10 or Windows 11
- Python 3.13 or later
- pip
- A modern web browser

### Python packages

The required packages are listed in `requirements.txt`:

- Django
- scikit-learn
- pandas
- NumPy
- joblib
- reportlab

## Project roles

| Role | Main functions |
|---|---|
| Admin | Manage patients and doctors, view predictions, view model performance and feature importance |
| Doctor | View the doctor dashboard and assigned/scheduled appointments |
| Patient | Register or log in, make predictions, view history, chat with the local assistant and book an appointment |

## Demo login details

The bundled SQLite database contains these example accounts:

| Role | Username | Password | Example name/email |
|---|---|---|---|
| Admin | `admin` | `Admin@123` | `admin@example.com` |
| Doctor | `dr_diabetes` | `Doctor@123` | Maya Sharma / `dr_diabetes@example.com` |
| Patient | `R@nu` | `Patient@123` | Radhika Sudhakar Mahajan / `ranu@gmail.com` |

To create or reset additional demo accounts:

```powershell
python manage.py createsuperuser
```

Admins can also add patients and doctors from the Admin Dashboard. Patients can register themselves from the registration page.

Login page:

<http://127.0.0.1:56000/accounts/login/>

The login page accepts a username or registered email address.

## Installation and setup

Open PowerShell inside the project folder containing `manage.py`.

### 1. Create a virtual environment

```powershell
python -m venv venv
```

### 2. Activate the virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell prevents script execution, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Apply database migrations

```powershell
python manage.py migrate
```

The included `db.sqlite3` already contains demo data and is ready to use. Back up this file before deleting or resetting it.

### 5. Start the server

```powershell
python manage.py runserver 56000
```

Then open:

- Login: <http://127.0.0.1:56000/accounts/login/>
- Registration: <http://127.0.0.1:56000/accounts/register/>
- Django admin: <http://127.0.0.1:56000/admin/>

If port `56000` is busy, use another port:

```powershell
python manage.py runserver 57000
```

A `run_server.bat` file is also included for Windows.

To stop the server, press `CTRL+C` in the PowerShell terminal.

## Starting from a fresh database

Create a backup before resetting the database.

```powershell
copy db.sqlite3 db.sqlite3.backup
del db.sqlite3
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 56000
```

After creating a fresh administrator, use the Admin Dashboard to add doctor and patient accounts.

## Main URLs

| Page | URL |
|---|---|
| Login | `/accounts/login/` |
| Register patient | `/accounts/register/` |
| Password reset | `/accounts/password-reset/` |
| Patient dashboard | `/accounts/patient/dashboard/` |
| Admin dashboard | `/accounts/admin/dashboard/` |
| Doctor dashboard | `/accounts/doctor/dashboard/` |
| Django administration | `/admin/` |

## Prediction inputs

All prediction fields are required because the machine-learning models expect the exact training features.

| Prediction | Required inputs |
|---|---|
| Diabetes | Pregnancies, glucose, diastolic blood pressure, BMI and age |
| Heart disease | Age, chest-pain category, resting blood pressure, cholesterol, maximum exercise heart rate, exercise-induced angina and ST depression |
| Kidney disease | Age, systolic and diastolic blood pressure, serum creatinine, BUN, GFR and hemoglobin |
| Breast cancer | Radius, texture, perimeter, area, concavity and concave points |

The prediction form contains **Load sample** buttons for demonstration. Sample values are not real patient advice and must not be interpreted as a diagnosis.

### Model output

The result is a machine-learning screening result with a model confidence score.

- A confidence score is not a clinically calibrated disease probability.
- `High Risk` or `Low Risk` is not a diagnosis.
- PDF reports and prediction history are educational records.

## Retraining the machine-learning models

Run this command from the project folder:

```powershell
python ml_training/train_selected.py
```

This command regenerates:

- Files in `ml_models/*.pkl`
- `ml_models/model_report.json`

The individual training scripts also call the compact training workflow:

```text
ml_training/
  preprocess_breast.py
  preprocess_diabetes.py
  preprocess_heart.py
  preprocess_parkinsons.py
  train_breast_cancer.py
  train_diabetes.py
  train_heart.py
  train_parkinsons.py
  train_selected.py
```

The included datasets are located in `datasets/`.

## Model information

| Disease | Selected model | Test accuracy | Test F1 |
|---|---|---:|---:|
| Diabetes | Random Forest | 78.57% | 67.96% |
| Heart disease | Logistic Regression | 73.77% | 70.37% |
| Kidney disease | Logistic Regression | 72.59% | 82.99% |
| Breast cancer | Support Vector Machine | 94.74% | 93.02% |

These values come from an 80/20 stratified split with `random_state=42`. They are dataset-level educational metrics, not proof of real-world clinical accuracy.

## Running tests

```powershell
python manage.py test
```

The tests cover authentication, patient and admin workflows, prediction form fields, prediction history and invalid input handling.

To test Django configuration and installed applications:

```powershell
python manage.py check
```

## Health assistant

The assistant is available to signed-in patients. It uses local, rule-based responses stored in the project. It:

- Does not call an external AI service
- Does not save chat messages
- Does not diagnose diseases
- Does not recommend treatment
- Provides only general screening and result explanations

## Project structure

```text
accounts/                    Authentication and role dashboards
disease_prediction_system/   Django settings and main URLs
doctors/                     Doctor profiles
patients/                    Patient profiles and prediction forms
prediction/                  Predictions and appointments
datasets/                    Raw and cleaned datasets
ml_models/                   Trained model and scaler files
ml_training/                 Data preprocessing and model training scripts
media/doctor_photos/         Doctor profile photos
static/css/                  CSS files
templates/                   Django HTML templates
manage.py                    Django command-line entry point
db.sqlite3                   Bundled SQLite database
requirements.txt             Python dependencies
run_server.bat               Windows server launcher
README.md                    Project documentation
```

## Common troubleshooting

### `django.core.exceptions.ImproperlyConfigured`

Run the command in the project folder containing `manage.py` and verify:

```powershell
python manage.py check
```

### Port already in use

Start the server on another port:

```powershell
python manage.py runserver 57000
```

### Virtual environment Python is missing

Create a new virtual environment using the installed system Python:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Dependency installation failed

Make sure Python and pip are available:

```powershell
python --version
python -m pip --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Migration or database error

If a migration causes a development-only database problem, restore a database backup or start a fresh database using the reset steps above.
