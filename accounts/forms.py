import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from patients.models import PatientProfile
from .models import CustomUser


def _style(form):
    """Give every field a Bootstrap look."""
    for field in form.fields.values():
        css = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
        field.widget.attrs['class'] = css


class PatientFieldsMixin:
    """Validation shared by the registration form and the admin edit form."""

    def clean_age(self):
        age = self.cleaned_data['age']
        if not 1 <= age <= 120:
            raise forms.ValidationError('Enter a valid age between 1 and 120.')
        return age

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip().replace(' ', '')
        if phone and not re.fullmatch(r'\+?\d{10,13}', phone):
            raise forms.ValidationError('Enter a valid phone number (10 to 13 digits).')
        return phone


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)
        self.fields['username'].label = 'Username or email'
        self.fields['username'].widget.attrs.update({'autofocus': True, 'placeholder': 'Username or email'})
        self.fields['password'].widget.attrs['placeholder'] = 'Password'

    def clean(self):
        identifier = self.cleaned_data.get('username')
        if identifier:
            identifier = identifier.strip()
            self.cleaned_data['username'] = identifier
            if not CustomUser.objects.filter(username=identifier).exists():
                email_matches = CustomUser.objects.filter(email__iexact=identifier)
                if email_matches.count() == 1:
                    self.cleaned_data['username'] = email_matches.get().get_username()
        return super().clean()


class PatientRegistrationForm(PatientFieldsMixin, UserCreationForm):
    """Creates the login account AND the patient profile in one step."""

    full_name = forms.CharField(max_length=100, label='Full name')
    age = forms.IntegerField(label='Age')
    gender = forms.ChoiceField(choices=PatientProfile.GENDER_CHOICES)
    phone = forms.CharField(max_length=15, required=False, label='Phone (optional)')

    class Meta:
        model = CustomUser
        fields = ('username', 'email')

    field_order = ['full_name', 'age', 'gender', 'phone', 'username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
        _style(self)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'patient'
        user.email = self.cleaned_data['email']
        user.save()
        PatientProfile.objects.create(
            user=user,
            full_name=self.cleaned_data['full_name'].strip(),
            age=self.cleaned_data['age'],
            gender=self.cleaned_data['gender'],
            phone=self.cleaned_data['phone'],
        )
        return user


class PatientEditForm(PatientFieldsMixin, forms.Form):
    """Admin edits a patient's account and profile."""

    full_name = forms.CharField(max_length=100, label='Full name')
    age = forms.IntegerField(label='Age')
    gender = forms.ChoiceField(choices=PatientProfile.GENDER_CHOICES)
    phone = forms.CharField(max_length=15, required=False)
    username = forms.CharField(max_length=150)
    email = forms.EmailField()

    def __init__(self, *args, patient, **kwargs):
        self.patient = patient
        super().__init__(*args, **kwargs)
        _style(self)

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if CustomUser.objects.filter(username__iexact=username).exclude(pk=self.patient.user_id).exists():
            raise forms.ValidationError('That username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exclude(pk=self.patient.user_id).exists():
            raise forms.ValidationError('That email is already used by another account.')
        return email

    @transaction.atomic
    def save(self):
        user = self.patient.user
        user.username = self.cleaned_data['username']
        user.email = self.cleaned_data['email']
        user.save()
        self.patient.full_name = self.cleaned_data['full_name'].strip()
        self.patient.age = self.cleaned_data['age']
        self.patient.gender = self.cleaned_data['gender']
        self.patient.phone = self.cleaned_data['phone']
        self.patient.save()
        return self.patient


class PasswordResetForm(forms.Form):
    """Patients reset their own password by proving the username + registered email."""

    username = forms.CharField(max_length=150)
    email = forms.EmailField(label='Registered email')
    new_password = forms.CharField(widget=forms.PasswordInput, label='New password')
    confirm_password = forms.CharField(widget=forms.PasswordInput, label='Confirm password')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)
        self.user = None

    def clean(self):
        cleaned = super().clean()
        username = cleaned.get('username')
        email = cleaned.get('email')
        new_password = cleaned.get('new_password')
        confirm = cleaned.get('confirm_password')

        if new_password and confirm and new_password != confirm:
            raise forms.ValidationError('The two passwords do not match.')

        if username and email:
            self.user = CustomUser.objects.filter(
                username__iexact=username.strip(), email__iexact=email.strip(), role='patient'
            ).first()
            if self.user is None:
                raise forms.ValidationError('No patient account matches that username and email.')
            if new_password:
                validate_password(new_password, self.user)
        return cleaned

    def save(self):
        self.user.set_password(self.cleaned_data['new_password'])
        self.user.save()
        return self.user
