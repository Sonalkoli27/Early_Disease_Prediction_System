from django.apps import apps
from django.test import TestCase
from django.urls import reverse

from patients.models import PatientProfile
from prediction.models import PredictionRecord
from .models import CustomUser

PASSWORD = 'Str0ng!Pass#2026'


def registration_data(**extra):
    data = {
        'full_name': 'Rahul Patil', 'age': 34, 'gender': 'Male', 'phone': '9876543210',
        'username': 'rahul', 'email': 'rahul@example.com',
        'password1': PASSWORD, 'password2': PASSWORD,
    }
    data.update(extra)
    return data


def make_patient(username='priya', email='priya@example.com', name='Priya Singh', age=30, gender='Female'):
    user = CustomUser.objects.create_user(username=username, email=email, password=PASSWORD, role='patient')
    return PatientProfile.objects.create(user=user, full_name=name, age=age, gender=gender)


def make_admin(username='admin'):
    return CustomUser.objects.create_superuser(username=username, email='admin@example.com', password=PASSWORD)


class RegistrationTests(TestCase):
    def test_register_stores_account_and_profile_and_logs_in(self):
        response = self.client.post(reverse('register'), registration_data())
        self.assertRedirects(response, reverse('patient_dashboard'))

        user = CustomUser.objects.get(username='rahul')
        self.assertEqual(user.role, 'patient')
        self.assertTrue(user.check_password(PASSWORD))
        profile = user.patientprofile
        self.assertEqual((profile.full_name, profile.age, profile.gender, profile.phone),
                         ('Rahul Patil', 34, 'Male', '9876543210'))
        # the new patient is already logged in
        self.assertEqual(self.client.get(reverse('patient_dashboard')).status_code, 200)

    def test_cannot_register_as_admin(self):
        self.client.post(reverse('register'), registration_data(role='admin', is_superuser='on'))
        user = CustomUser.objects.get(username='rahul')
        self.assertEqual(user.role, 'patient')
        self.assertFalse(user.is_superuser)

    def test_registration_validation(self):
        make_patient(username='rahul', email='taken@example.com')
        bad_cases = [
            registration_data(),                                     # username already taken
            registration_data(username='new1', email='taken@example.com'),   # email already used
            registration_data(username='new2', password2='different'),
            registration_data(username='new3', age=0),
            registration_data(username='new4', age=200),
            registration_data(username='new5', phone='abc'),
            registration_data(username='new6', password1='123', password2='123'),
        ]
        before = CustomUser.objects.count()
        for data in bad_cases:
            response = self.client.post(reverse('register'), data)
            self.assertEqual(response.status_code, 200, data)       # form shown again with errors
        self.assertEqual(CustomUser.objects.count(), before)        # nothing was stored

    def test_nothing_half_saved(self):
        self.client.post(reverse('register'), registration_data(age=0))
        self.assertFalse(CustomUser.objects.filter(username='rahul').exists())
        self.assertEqual(PatientProfile.objects.count(), 0)


class LoginTests(TestCase):
    def test_login_password_can_be_shown_or_hidden(self):
        response = self.client.get(reverse('login'))

        self.assertContains(response, 'type="password"')
        self.assertContains(response, 'id="password-visibility-toggle"')
        self.assertContains(response, 'aria-label="Show password"')
        self.assertContains(response, "passwordInput.type = showPassword ? 'text' : 'password'")

    def test_patient_login_and_redirect(self):
        make_patient()
        response = self.client.post(reverse('login'), {'username': 'priya', 'password': PASSWORD})
        self.assertRedirects(response, reverse('patient_dashboard'))

    def test_patient_can_login_with_registered_email(self):
        make_patient()
        response = self.client.post(reverse('login'), {
            'username': 'PRIYA@EXAMPLE.COM', 'password': PASSWORD,
        })
        self.assertRedirects(response, reverse('patient_dashboard'))

    def test_admin_login_and_redirect(self):
        make_admin()
        response = self.client.post(reverse('login'), {'username': 'admin', 'password': PASSWORD})
        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_wrong_password_rejected(self):
        make_patient()
        response = self.client.post(reverse('login'), {'username': 'priya', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a correct username and password')

    def test_logout(self):
        make_patient()
        self.client.login(username='priya', password=PASSWORD)
        self.client.get(reverse('logout'))
        self.assertEqual(self.client.get(reverse('patient_dashboard')).status_code, 302)

    def test_superuser_is_always_admin(self):
        self.assertEqual(make_admin().role, 'admin')


class AccessControlTests(TestCase):
    def test_anonymous_redirected_to_login(self):
        for name in ['patient_dashboard', 'admin_dashboard', 'manage_patients', 'predictions',
                     'model_performance', 'feature_importance', 'diabetes_form']:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn('/accounts/login/', response['Location'])

    def test_patient_blocked_from_admin_pages(self):
        make_patient()
        self.client.login(username='priya', password=PASSWORD)
        for name in ['admin_dashboard', 'manage_patients', 'add_patient', 'predictions',
                     'model_performance', 'feature_importance']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_admin_blocked_from_patient_pages(self):
        make_admin()
        self.client.login(username='admin', password=PASSWORD)
        for name in ['patient_dashboard', 'diabetes_form', 'heart_form', 'kidney_form', 'breast_cancer_form']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_doctor_module_is_available(self):
        self.assertTrue(apps.is_installed('doctors'))
        self.assertIn('doctor', [c[0] for c in CustomUser.ROLE_CHOICES])
        for path in ['/accounts/doctor-dashboard/', '/accounts/manage-doctors/', '/accounts/add-doctor/']:
            self.assertIn(self.client.get(path).status_code, (302, 403, 200), path)


class HealthAssistantTests(TestCase):
    def test_patient_can_open_assistant_page(self):
        make_patient()
        self.client.login(username='priya', password=PASSWORD)
        response = self.client.get(reverse('health_assistant'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Health Information Assistant')

    def test_assistant_requires_patient_login(self):
        response = self.client.get(reverse('health_assistant'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])

    def test_admin_can_use_assistant(self):
        make_admin()
        self.client.login(username='admin', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('health_assistant')).status_code, 200)
        self.assertEqual(self.client.post(reverse('health_assistant_reply'), {'message': 'hello'}).status_code, 200)

    def test_reply_explains_screening_and_limits_input(self):
        make_patient()
        self.client.login(username='priya', password=PASSWORD)
        response = self.client.post(reverse('health_assistant_reply'), {
            'message': 'What measurements are used for diabetes?'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('glucose, BMI, age', response.json()['reply'])

        self.assertEqual(self.client.post(reverse('health_assistant_reply'), {'message': ''}).status_code, 400)
        response = self.client.post(reverse('health_assistant_reply'), {'message': 'x' * 501})
        self.assertEqual(response.status_code, 400)

    def test_diabetes_symptoms_answer(self):
        make_patient()
        self.client.login(username='priya', password=PASSWORD)
        response = self.client.post(reverse('health_assistant_reply'), {
            'message': 'What are the common symptoms of diabetes?'})
        self.assertEqual(response.status_code, 200)
        reply = response.json()['reply']
        self.assertIn('frequent urination', reply.lower())
        self.assertIn('qualified healthcare professional', reply.lower())
        self.assertEqual(PredictionRecord.objects.count(), 0)

    def test_result_question_includes_medical_safety_context(self):
        make_patient()
        self.client.login(username='priya', password=PASSWORD)
        response = self.client.post(reverse('health_assistant_reply'), {'message': 'What does high risk mean?'})
        self.assertIn('not a diagnosis', response.json()['reply'])
        self.assertEqual(PredictionRecord.objects.count(), 0)


class AdminPagesTests(TestCase):
    def setUp(self):
        make_admin()
        self.patient = make_patient()
        PredictionRecord.objects.create(patient=self.patient, disease_type='diabetes', input_data={},
                                        prediction_result='High Risk', confidence_score=90.0)
        PredictionRecord.objects.create(patient=self.patient, disease_type='breast_cancer', input_data={},
                                        prediction_result='Low Risk', confidence_score=80.0)
        self.client.login(username='admin', password=PASSWORD)

    def test_all_admin_pages_render(self):
        for name in ['admin_dashboard', 'predictions', 'manage_patients', 'add_patient',
                     'model_performance', 'feature_importance']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_dashboard_numbers(self):
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.context['total_patients'], 1)
        self.assertEqual(response.context['total_predictions'], 2)
        self.assertEqual(response.context['high_risk_count'], 1)
        self.assertEqual(response.context['low_risk_count'], 1)
        data = response.context['chart_data']
        self.assertEqual(data['disease_total'], [1, 0, 0, 1])         # diabetes, heart, kidney, breast cancer

    def test_predictions_filter(self):
        response = self.client.get(reverse('predictions'), {'disease': 'diabetes'})
        self.assertEqual(len(response.context['predictions']), 1)

    def test_admin_adds_patient(self):
        response = self.client.post(reverse('add_patient'), registration_data(username='newpat', email='n@example.com'))
        self.assertRedirects(response, reverse('manage_patients'))
        self.assertEqual(CustomUser.objects.get(username='newpat').role, 'patient')
        self.assertTrue(PatientProfile.objects.filter(user__username='newpat').exists())
        # admin stays logged in as admin (not switched to the new patient)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 200)

    def test_admin_edits_patient(self):
        response = self.client.post(reverse('edit_patient', args=[self.patient.id]), {
            'full_name': 'Priya S. Singh', 'age': 31, 'gender': 'Female', 'phone': '',
            'username': 'priya2', 'email': 'priya2@example.com'})
        self.assertRedirects(response, reverse('manage_patients'))
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.full_name, 'Priya S. Singh')
        self.assertEqual(self.patient.user.username, 'priya2')

    def test_edit_rejects_taken_username(self):
        make_patient(username='other', email='other@example.com', name='Other')
        response = self.client.post(reverse('edit_patient', args=[self.patient.id]), {
            'full_name': 'Priya', 'age': 30, 'gender': 'Female', 'phone': '',
            'username': 'other', 'email': 'priya@example.com'})
        self.assertEqual(response.status_code, 200)
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.user.username, 'priya')

    def test_delete_is_post_only_and_removes_everything(self):
        url = reverse('delete_patient', args=[self.patient.id])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertTrue(PatientProfile.objects.filter(id=self.patient.id).exists())
        self.assertRedirects(self.client.post(url), reverse('manage_patients'))
        self.assertFalse(CustomUser.objects.filter(username='priya').exists())
        self.assertEqual(PredictionRecord.objects.count(), 0)

    def test_admin_account_cannot_be_deleted_through_patient_delete(self):
        admin_user = CustomUser.objects.get(username='admin')
        stray = PatientProfile.objects.create(user=admin_user, full_name='x', age=1, gender='Male')
        self.assertEqual(self.client.post(reverse('delete_patient', args=[stray.id])).status_code, 403)
        self.assertTrue(CustomUser.objects.filter(username='admin').exists())


class PasswordResetTests(TestCase):
    def test_reset_with_matching_email(self):
        make_patient()
        response = self.client.post(reverse('password_reset'), {
            'username': 'priya', 'email': 'priya@example.com',
            'new_password': 'N3w!Password#77', 'confirm_password': 'N3w!Password#77'})
        self.assertRedirects(response, reverse('login'))
        self.assertTrue(CustomUser.objects.get(username='priya').check_password('N3w!Password#77'))

    def test_reset_fails_with_wrong_email(self):
        make_patient()
        response = self.client.post(reverse('password_reset'), {
            'username': 'priya', 'email': 'wrong@example.com',
            'new_password': 'N3w!Password#77', 'confirm_password': 'N3w!Password#77'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(CustomUser.objects.get(username='priya').check_password(PASSWORD))

    def test_admin_password_cannot_be_reset_here(self):
        make_admin()
        response = self.client.post(reverse('password_reset'), {
            'username': 'admin', 'email': 'admin@example.com',
            'new_password': 'N3w!Password#77', 'confirm_password': 'N3w!Password#77'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(CustomUser.objects.get(username='admin').check_password(PASSWORD))
