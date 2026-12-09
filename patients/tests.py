from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser
from prediction.models import PredictionRecord
from .forms import BreastCancerForm, DiabetesForm, HeartForm, KidneyDiseaseForm
from .models import PatientProfile
from .samples import SAMPLES

PASSWORD = 'Str0ng!Pass#2026'
CHECKS = {
    'diabetes': ('diabetes_form', DiabetesForm),
    'heart': ('heart_form', HeartForm),
    'kidney': ('kidney_form', KidneyDiseaseForm),
    'breast_cancer': ('breast_cancer_form', BreastCancerForm),
}


class PredictionTests(TestCase):
    def setUp(self):
        user = CustomUser.objects.create_user('priya', 'priya@example.com', PASSWORD, role='patient')
        self.profile = PatientProfile.objects.create(user=user, full_name='Priya Singh', age=30, gender='Female')
        self.client.login(username='priya', password=PASSWORD)

    def test_all_prediction_pages_open(self):
        for disease, (url_name, _) in CHECKS.items():
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 200, disease)

    def test_forms_have_reduced_field_counts(self):
        expected = {'diabetes': 5, 'heart': 7, 'kidney': 7, 'breast_cancer': 6}
        for disease, (_, form_class) in CHECKS.items():
            self.assertEqual(len(form_class.base_fields), expected[disease])

    def test_demo_samples_are_valid_and_classify(self):
        for disease, (url_name, form_class) in CHECKS.items():
            for level, expected in (('high', 'High Risk'), ('low', 'Low Risk')):
                form = form_class(SAMPLES[disease][level])
                self.assertTrue(form.is_valid(), (disease, level, form.errors))
                response = self.client.post(reverse(url_name), SAMPLES[disease][level])
                self.assertEqual(response.status_code, 200)
                record = response.context['record']
                self.assertIsNotNone(record)
                self.assertEqual(record.prediction_result, expected, (disease, level))
                self.assertGreaterEqual(record.confidence_score, 50)
                self.assertEqual(record.patient, self.profile)
        self.assertEqual(PredictionRecord.objects.count(), 8)

    def test_invalid_input_does_not_save_prediction(self):
        bad = dict(SAMPLES['diabetes']['high'], glucose='not-a-number')
        response = self.client.post(reverse('diabetes_form'), bad)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['record'])
        self.assertEqual(PredictionRecord.objects.count(), 0)

    def test_prediction_risk_meter_uses_native_progress_without_inline_css(self):
        response = self.client.post(reverse('diabetes_form'), SAMPLES['diabetes']['high'])

        self.assertContains(response, '<progress class="prediction-risk-meter')
        self.assertContains(response, 'aria-label="Model confidence in the predicted class:')
        self.assertNotContains(response, 'style="height:10px;"')
        self.assertNotContains(response, 'style="width:')

    def test_patient_dashboard_shows_history(self):
        self.client.post(reverse('heart_form'), SAMPLES['heart']['high'])
        response = self.client.get(reverse('patient_dashboard'))
        self.assertEqual(response.context['total'], 1)
        self.assertContains(response, 'Heart Disease')
        self.assertContains(response, reverse('prediction_pdf', args=[PredictionRecord.objects.get().pk]))

    def test_patient_can_download_own_prediction_pdf(self):
        prediction = PredictionRecord.objects.create(
            patient=self.profile,
            disease_type='heart',
            input_data={'age': 24, 'cp': 0, 'trestbps': 50.0, 'exang': 0},
            prediction_result='High Risk',
            confidence_score=99.89,
        )

        response = self.client.get(reverse('prediction_pdf', args=[prediction.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment;', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF-'))

    def test_pdf_measurements_use_form_labels_and_choice_names(self):
        from accounts.views import _prediction_measurement_rows

        prediction = PredictionRecord(
            patient=self.profile,
            disease_type='heart',
            input_data={'age': 24, 'cp': 0, 'trestbps': 50.0, 'exang': 0},
            prediction_result='High Risk',
            confidence_score=99.89,
        )

        self.assertEqual(
            _prediction_measurement_rows(prediction),
            [
                ('Age (years)', '24'),
                ('Chest pain type', 'Typical angina'),
                ('Resting blood pressure (mmHg)', '50'),
                ('Exercise-induced angina', 'No'),
            ],
        )

    def test_patient_cannot_download_another_patients_prediction(self):
        other_user = CustomUser.objects.create_user(
            'other', 'other@example.com', PASSWORD, role='patient',
        )
        other_profile = PatientProfile.objects.create(
            user=other_user, full_name='Other Patient', age=42, gender='Male',
        )
        prediction = PredictionRecord.objects.create(
            patient=other_profile,
            disease_type='diabetes',
            input_data={'glucose': 110},
            prediction_result='Low Risk',
            confidence_score=80,
        )

        response = self.client.get(reverse('prediction_pdf', args=[prediction.pk]))

        self.assertEqual(response.status_code, 404)

    def test_admin_cannot_download_patient_prediction_pdf(self):
        admin = CustomUser.objects.create_superuser(
            username='admin', email='admin@example.com', password=PASSWORD,
        )
        self.client.force_login(admin)
        prediction = PredictionRecord.objects.create(
            patient=self.profile,
            disease_type='diabetes',
            input_data={'glucose': 110},
            prediction_result='Low Risk',
            confidence_score=80,
        )

        response = self.client.get(reverse('prediction_pdf', args=[prediction.pk]))

        self.assertEqual(response.status_code, 403)

    def test_heart_model_uses_high_risk_as_positive_class(self):
        from .views import classify
        row = SAMPLES['heart']['high']
        _, form_class = CHECKS['heart']
        form = form_class(row)
        self.assertTrue(form.is_valid(), form.errors)
        values = [form.cleaned_data[name] for name in form_class.FEATURES]
        self.assertEqual(classify('heart', values)[0], 'High Risk')
