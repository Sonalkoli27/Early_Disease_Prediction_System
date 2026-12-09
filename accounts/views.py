from functools import wraps
from io import BytesIO

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.html import escape
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django import forms
from django.utils import timezone
from doctors.models import DoctorProfile
from prediction.models import PredictionRecord, Appointment
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from patients.forms import BreastCancerForm, DiabetesForm, HeartForm, KidneyDiseaseForm
from patients.models import PatientProfile
from prediction.models import PredictionRecord
from .assistant import build_assistant_reply
from .forms import LoginForm, PasswordResetForm, PatientEditForm, PatientRegistrationForm
from .models import CustomUser


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def role_required(role):
    """Allow the view only for users having the given role."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user.role != role:
                return HttpResponseForbidden("You don't have permission to view this page.")
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def home_for(user):
    if user.role == 'admin':
        return 'admin_dashboard'
    if user.role == 'doctor':
        return 'doctor_dashboard'
    return 'patient_dashboard'


# ----------------------------------------------------------------------------
# Authentication
# ----------------------------------------------------------------------------
def register_view(request):
    """Patient self-registration. Stores the login account and the patient profile."""
    if request.user.is_authenticated:
        return redirect(home_for(request.user))

    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome, {user.patientprofile.full_name}! Your account has been created.')
            return redirect('patient_dashboard')
    else:
        form = PatientRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect(home_for(request.user))

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect(home_for(user))
    else:
        form = LoginForm(request)
    return render(request, 'accounts/login.html', {'form': form, 'next': request.GET.get('next', '')})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def role_redirect_view(request):
    return redirect(home_for(request.user))


class AddUserForm(forms.Form):
    role = forms.ChoiceField(initial='patient', choices=(('patient', 'Patient'), ('doctor', 'Doctor')), widget=forms.Select(attrs={'class': 'form-select'}))
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    full_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))
    age = forms.IntegerField(required=False, min_value=1, max_value=120, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    gender = forms.ChoiceField(required=False, choices=PatientProfile.GENDER_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    phone = forms.CharField(required=False, max_length=15, widget=forms.TextInput(attrs={'class': 'form-control'}))
    specialty = forms.ChoiceField(required=False, choices=DoctorProfile.SPECIALTY_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    qualification = forms.CharField(required=False, max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    experience_years = forms.IntegerField(required=False, min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    photo = forms.ImageField(required=False, widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if CustomUser.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('That username is already in use.')
        return username

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get('role')
        if role == 'patient':
            if not cleaned.get('age'):
                self.add_error('age', 'Age is required for patient accounts.')
            if not cleaned.get('gender'):
                self.add_error('gender', 'Gender is required for patient accounts.')
        if role == 'doctor':
            if not cleaned.get('specialty'):
                self.add_error('specialty', 'Specialty is required for doctor accounts.')
        return cleaned


class AddDoctorForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))
    password = forms.CharField(required=False, widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    full_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))
    specialty = forms.ChoiceField(choices=DoctorProfile.SPECIALTY_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    qualification = forms.CharField(required=False, max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))
    experience_years = forms.IntegerField(required=False, min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    phone = forms.CharField(required=False, max_length=15, widget=forms.TextInput(attrs={'class': 'form-control'}))


def password_reset_view(request):
    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Password changed successfully. You can log in now.')
            return redirect('login')
    else:
        form = PasswordResetForm()
    return render(request, 'accounts/password_reset.html', {'form': form})


class AppointmentForm(forms.Form):
    doctor = forms.ModelChoiceField(queryset=DoctorProfile.objects.none(), widget=forms.Select(attrs={'class': 'form-select'}))
    appointment_date = forms.DateField(widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))
    appointment_time = forms.TimeField(widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}))
    reason = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': 'form-control'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}))

    def clean_appointment_date(self):
        value = self.cleaned_data['appointment_date']
        if value < timezone.localdate():
            raise forms.ValidationError('Appointment date cannot be in the past.')
        return value


# ----------------------------------------------------------------------------
# Patient
# ----------------------------------------------------------------------------
PREDICTION_FORMS = {
    'diabetes': DiabetesForm,
    'heart': HeartForm,
    'kidney': KidneyDiseaseForm,
    'breast_cancer': BreastCancerForm,
}


def _prediction_measurement_rows(prediction):
    form_class = PREDICTION_FORMS.get(prediction.disease_type)
    rows = []
    for name, value in prediction.input_data.items():
        field = form_class.base_fields.get(name) if form_class else None
        label = field.label if field and field.label else name.replace('_', ' ').title()
        display_value = format(value, 'g') if isinstance(value, float) else str(value)

        if field:
            for choice_value, choice_label in getattr(field, 'choices', ()):
                if str(choice_value) == str(value):
                    display_value = str(choice_label)
                    break

        rows.append((label, display_value))
    return rows


@login_required
@role_required('patient')
def patient_dashboard_view(request):
    profile = get_object_or_404(PatientProfile, user=request.user)
    predictions = profile.predictions.all()[:10]
    return render(request, 'accounts/patient_dashboard.html', {
        'profile': profile,
        'predictions': predictions,
        'total': profile.predictions.count(),
    })


@login_required
@role_required('patient')
def book_appointment_view(request, prediction_id):
    profile = get_object_or_404(PatientProfile, user=request.user)
    prediction = get_object_or_404(PredictionRecord, pk=prediction_id, patient=profile)

    specialty_map = {
        'diabetes': 'Diabetes',
        'heart': 'Heart Disease',
        'kidney': 'Kidney Disease',
        'breast_cancer': 'Breast Cancer',
    }
    specialty = specialty_map.get(prediction.disease_type)
    doctors = DoctorProfile.objects.filter(specialty=specialty)

    form = AppointmentForm(request.POST or None)
    form.fields['doctor'].queryset = doctors
    if request.method == 'POST' and form.is_valid():
        doctor = form.cleaned_data['doctor']
        appointment_date = form.cleaned_data['appointment_date']
        appointment_time = form.cleaned_data['appointment_time']
        slot_taken = Appointment.objects.filter(
            doctor=doctor,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
        ).exclude(status='cancelled').exists()
        if slot_taken:
            form.add_error('appointment_time', 'This slot is already booked.')
        else:
            Appointment.objects.create(
                patient=profile,
                doctor=doctor,
                prediction=prediction,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
                reason=form.cleaned_data['reason'],
                notes=form.cleaned_data['notes'],
            )
            messages.success(request, 'Appointment request submitted successfully.')
            return redirect('patient_appointments')

    return render(request, 'accounts/book_appointment.html', {
        'form': form,
        'prediction': prediction,
        'doctors': doctors,
    })


@login_required
@role_required('patient')
def patient_appointments_view(request):
    profile = get_object_or_404(PatientProfile, user=request.user)
    appointments = Appointment.objects.filter(patient=profile).select_related('doctor', 'prediction')
    return render(request, 'accounts/patient_appointments.html', {'appointments': appointments})


@login_required
@role_required('doctor')
def doctor_dashboard_view(request):
    profile = get_object_or_404(DoctorProfile, user=request.user)
    appointments = Appointment.objects.filter(doctor=profile).select_related('patient', 'prediction')
    return render(request, 'accounts/doctor_dashboard.html', {'doctor': profile, 'appointments': appointments})


@login_required
@role_required('doctor')
@require_POST
def update_appointment_status_view(request, appointment_id):
    profile = get_object_or_404(DoctorProfile, user=request.user)
    appointment = get_object_or_404(Appointment, pk=appointment_id, doctor=profile)
    status = request.POST.get('status')
    if status in dict(Appointment.STATUS_CHOICES):
        appointment.status = status
        appointment.save(update_fields=['status'])
        messages.success(request, 'Appointment status updated.')
    return redirect('doctor_dashboard')


@login_required
def assistant_view(request):
    return render(request, 'accounts/assistant.html')


@login_required
@require_POST
def assistant_reply_view(request):
    message = request.POST.get('message', '').strip()
    if not message:
        return JsonResponse({'error': 'Enter a question to continue.'}, status=400)
    if len(message) > 500:
        return JsonResponse({'error': 'Keep your question under 500 characters.'}, status=400)
    return JsonResponse({'reply': build_assistant_reply(message)})


@login_required
@role_required('patient')
def prediction_pdf_view(request, prediction_id):
    profile = get_object_or_404(PatientProfile, user=request.user)
    prediction = get_object_or_404(
        PredictionRecord,
        pk=prediction_id,
        patient=profile,
    )

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f'{prediction.disease_label} screening summary',
        author='Early Disease Prediction and Classification System',
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Title'],
        alignment=TA_CENTER,
        textColor=colors.HexColor('#172554'),
        spaceAfter=6 * mm,
    )
    heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        textColor=colors.HexColor('#0D9488'),
        spaceBefore=5 * mm,
        spaceAfter=3 * mm,
    )
    body_style = styles['BodyText']
    story = [
        Paragraph('Screening Result Summary', title_style),
        Paragraph(escape(prediction.disease_label), styles['Heading2']),
        Spacer(1, 3 * mm),
    ]

    result_color = '#B91C1C' if prediction.prediction_result == 'High Risk' else '#0D9488'
    result_text = escape(prediction.prediction_result)
    result_paragraph = Paragraph(
        f'<font color="{result_color}"><b>{result_text}</b></font>',
        body_style,
    )
    summary_rows = [
        ['Patient', escape(profile.full_name)],
        ['Age / gender', f'{profile.age} years / {escape(profile.gender)}'],
        ['Result', result_paragraph],
        ['Model score', f'{prediction.confidence_score:.2f}% confidence in the predicted class'],
        ['Date', timezone.localtime(prediction.created_at).strftime('%d %b %Y, %I:%M %p')],
    ]
    summary = Table(summary_rows, colWidths=[38 * mm, 122 * mm], hAlign='LEFT')
    summary.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F1F5F9')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#172554')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('LEADING', (0, 0), (-1, -1), 15),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LINEBELOW', (0, 0), (-1, -1), .5, colors.HexColor('#E2E8F0')),
        ('BOX', (0, 0), (-1, -1), .5, colors.HexColor('#E2E8F0')),
    ]))
    story.extend([summary, Paragraph('Measurements provided', heading_style)])

    measurement_rows = [['Measurement', 'Recorded value']]
    for label, value in _prediction_measurement_rows(prediction):
        measurement_rows.append([
            escape(str(label)),
            escape(value),
        ])
    measurements = Table(measurement_rows, colWidths=[80 * mm, 80 * mm], repeatRows=1, hAlign='LEFT')
    measurements.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#172554')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('LEADING', (0, 0), (-1, -1), 13),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 9),
        ('RIGHTPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('GRID', (0, 0), (-1, -1), .4, colors.HexColor('#E2E8F0')),
    ]))
    story.extend([
        measurements,
        Spacer(1, 8 * mm),
        Paragraph(
            '<b>Important:</b> This is an educational screening estimate, not a medical diagnosis. '
            'The model score is not a clinically calibrated disease probability. Please discuss '
            'the result with a qualified healthcare professional.',
            body_style,
        ),
    ])
    document.build(story)

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="prediction-{prediction.pk}-{prediction.disease_type}.pdf"'
    )
    return response


# ----------------------------------------------------------------------------
# Admin
# ----------------------------------------------------------------------------
DISEASES = ['diabetes', 'heart', 'kidney', 'breast_cancer']
DISEASE_LABELS = ['Diabetes', 'Heart Disease', 'Kidney Disease', 'Breast Cancer']


@login_required
@role_required('admin')
def admin_dashboard_view(request):
    records = PredictionRecord.objects.all()

    per_disease = {
        row['disease_type']: row
        for row in records.values('disease_type').annotate(
            total=Count('id'),
            high=Count('id', filter=Q(prediction_result='High Risk')),
            low=Count('id', filter=Q(prediction_result='Low Risk')),
        )
    }

    def series(key):
        return [per_disease.get(d, {}).get(key, 0) for d in DISEASES]

    by_date = (
        records.annotate(date=TruncDate('created_at'))
        .values('date').annotate(count=Count('id')).order_by('date')
    )

    chart_data = {
        'disease_labels': DISEASE_LABELS,
        'disease_total': series('total'),
        'disease_high': series('high'),
        'disease_low': series('low'),
        'date_labels': [row['date'].strftime('%d %b') for row in by_date],
        'date_counts': [row['count'] for row in by_date],
    }

    return render(request, 'accounts/admin_dashboard.html', {
        'total_patients': PatientProfile.objects.count(),
        'total_predictions': records.count(),
        'high_risk_count': records.filter(prediction_result='High Risk').count(),
        'low_risk_count': records.filter(prediction_result='Low Risk').count(),
        'recent_predictions': records.select_related('patient')[:5],
        'chart_data': chart_data,
    })


@login_required
@role_required('admin')
def predictions_view(request):
    records = PredictionRecord.objects.select_related('patient__user')
    disease = request.GET.get('disease', '')
    if disease in DISEASES:
        records = records.filter(disease_type=disease)
    return render(request, 'accounts/predictions.html', {
        'predictions': records,
        'selected': disease,
        'diseases': list(zip(DISEASES, DISEASE_LABELS)),
    })


@login_required
@role_required('admin')
def add_user_view(request):
    form = AddUserForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        role = form.cleaned_data['role']
        user = CustomUser.objects.create_user(
            username=form.cleaned_data['username'],
            email=form.cleaned_data['email'],
            password=form.cleaned_data['password'],
            role=role,
        )
        if role == 'patient':
            PatientProfile.objects.create(
                user=user,
                full_name=form.cleaned_data['full_name'],
                age=form.cleaned_data['age'],
                gender=form.cleaned_data['gender'],
                phone=form.cleaned_data['phone'],
            )
            messages.success(request, 'Patient account created successfully.')
        else:
            DoctorProfile.objects.create(
                user=user,
                full_name=form.cleaned_data['full_name'],
                specialty=form.cleaned_data['specialty'],
                qualification=form.cleaned_data['qualification'],
                experience_years=form.cleaned_data['experience_years'] or 0,
                phone=form.cleaned_data['phone'],
                photo=form.cleaned_data['photo'],
            )
            messages.success(request, 'Doctor account created successfully.')
        return redirect('manage_patients' if role == 'patient' else 'manage_doctors')
    return render(request, 'accounts/add_user.html', {'form': form})


@login_required
@role_required('admin')
def add_patient_view(request):
    data = request.POST.copy() if request.method == 'POST' else None
    if data is not None:
        data['role'] = 'patient'
    form = AddUserForm(data, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        user = CustomUser.objects.create_user(
            username=form.cleaned_data['username'],
            email=form.cleaned_data['email'],
            password=form.cleaned_data['password'],
            role='patient',
        )
        PatientProfile.objects.create(
            user=user,
            full_name=form.cleaned_data['full_name'],
            age=form.cleaned_data['age'],
            gender=form.cleaned_data['gender'],
            phone=form.cleaned_data['phone'],
        )
        messages.success(request, 'Patient account created successfully.')
        return redirect('manage_patients')
    return render(request, 'accounts/add_user.html', {'form': form})


@login_required
@role_required('admin')
def manage_doctors_view(request):
    doctors = DoctorProfile.objects.select_related('user').all()
    return render(request, 'accounts/manage_doctors.html', {'doctors': doctors})


@login_required
@role_required('admin')
def add_doctor_view(request):
    form = AddDoctorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if CustomUser.objects.filter(username=form.cleaned_data['username']).exists():
            form.add_error('username', 'This username is already in use.')
        else:
            user = CustomUser.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                role='doctor',
            )
            DoctorProfile.objects.create(
                user=user,
                full_name=form.cleaned_data['full_name'],
                specialty=form.cleaned_data['specialty'],
                qualification=form.cleaned_data['qualification'],
                experience_years=form.cleaned_data['experience_years'] or 0,
                phone=form.cleaned_data['phone'],
            )
            messages.success(request, 'Doctor account created successfully.')
            return redirect('manage_doctors')
    return render(request, 'accounts/add_doctor.html', {'form': form})


@login_required
@role_required('admin')
def edit_doctor_view(request, doctor_id):
    doctor = get_object_or_404(DoctorProfile.objects.select_related('user'), pk=doctor_id)
    form = AddDoctorForm(request.POST or None, request.FILES or None)
    if request.method == 'GET':
        form = AddDoctorForm(initial={
            'username': doctor.user.username,
            'email': doctor.user.email,
            'full_name': doctor.full_name,
            'specialty': doctor.specialty,
            'qualification': doctor.qualification,
            'experience_years': doctor.experience_years,
            'phone': doctor.phone,
        })
    elif form.is_valid():
        username = form.cleaned_data['username'].strip()
        if CustomUser.objects.filter(username__iexact=username).exclude(pk=doctor.user_id).exists():
            form.add_error('username', 'That username is already in use.')
        else:
            doctor.user.username = username
            doctor.user.email = form.cleaned_data['email']
            if form.cleaned_data['password']:
                doctor.user.set_password(form.cleaned_data['password'])
            doctor.user.save()
            doctor.full_name = form.cleaned_data['full_name']
            doctor.specialty = form.cleaned_data['specialty']
            doctor.qualification = form.cleaned_data['qualification']
            doctor.experience_years = form.cleaned_data['experience_years'] or 0
            doctor.phone = form.cleaned_data['phone']
            if getattr(form.cleaned_data['photo'], 'name', ''):
                doctor.photo = form.cleaned_data['photo']
            doctor.save()
            messages.success(request, 'Doctor details updated successfully.')
            return redirect('manage_doctors')
    return render(request, 'accounts/edit_doctor.html', {'form': form, 'doctor': doctor})


@login_required
@role_required('admin')
def delete_doctor_view(request, doctor_id):
    doctor = get_object_or_404(DoctorProfile.objects.select_related('user'), pk=doctor_id)
    if request.method == 'POST':
        username = doctor.user.username
        doctor.user.delete()
        messages.success(request, f'Doctor account "{username}" deleted.')
        return redirect('manage_doctors')
    return render(request, 'accounts/delete_doctor.html', {'doctor': doctor})


@login_required
@role_required('admin')
def manage_patients_view(request):
    patients = PatientProfile.objects.select_related('user').order_by('full_name')
    return render(request, 'accounts/manage_patients.html', {'patients': patients})


@login_required
@role_required('admin')
def add_patient_view(request):
    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()          # saves account + profile, does NOT log in
            messages.success(request, f'Patient "{user.patientprofile.full_name}" added successfully.')
            return redirect('manage_patients')
    else:
        form = PatientRegistrationForm()
    return render(request, 'accounts/add_patient.html', {'form': form})


@login_required
@role_required('admin')
def edit_patient_view(request, patient_id):
    patient = get_object_or_404(PatientProfile.objects.select_related('user'), id=patient_id)
    if request.method == 'POST':
        form = PatientEditForm(request.POST, patient=patient)
        if form.is_valid():
            form.save()
            messages.success(request, 'Patient details updated.')
            return redirect('manage_patients')
    else:
        form = PatientEditForm(patient=patient, initial={
            'full_name': patient.full_name, 'age': patient.age, 'gender': patient.gender,
            'phone': patient.phone, 'username': patient.user.username, 'email': patient.user.email,
        })
    return render(request, 'accounts/edit_patient.html', {'form': form, 'patient': patient})


@login_required
@role_required('admin')
@require_POST
def delete_patient_view(request, patient_id):
    patient = get_object_or_404(PatientProfile.objects.select_related('user'), id=patient_id)
    user = patient.user
    if user.role != 'patient' or user.is_superuser:
        return HttpResponseForbidden('Only patient accounts can be deleted here.')
    name = patient.full_name
    user.delete()               # also removes the profile and all prediction records
    messages.success(request, f'Patient "{name}" and their records were deleted.')
    return redirect('manage_patients')


# ----------------------------------------------------------------------------
# Admin: classification report pages (results measured during model training)
# ----------------------------------------------------------------------------
def _model_report():
    """Read metrics generated by the exact compact-feature model training run."""
    import json
    from django.conf import settings
    path = settings.BASE_DIR / 'ml_models' / 'model_report.json'
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


@login_required
@role_required('admin')
def model_performance_view(request):
    report = _model_report()
    labels = {'diabetes': 'Diabetes', 'heart': 'Heart Disease', 'kidney': 'Kidney Disease', 'breast_cancer': 'Breast Cancer'}
    rows = [{'disease': labels[key], **value} for key, value in report.items()]
    return render(request, 'accounts/model_performance.html', {'model_results': rows})


@login_required
@role_required('admin')
def feature_importance_view(request):
    report = _model_report()
    labels = {'diabetes': 'Diabetes', 'heart': 'Heart Disease', 'kidney': 'Kidney Disease', 'breast_cancer': 'Breast Cancer'}
    data = {labels[key]: value.get('features', []) for key, value in report.items()}
    return render(request, 'accounts/feature_importance.html', {'feature_data': data})
