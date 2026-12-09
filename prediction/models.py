from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from patients.models import PatientProfile
from doctors.models import DoctorProfile


class PredictionRecord(models.Model):
    """One saved prediction (one disease check for one patient)."""

    DISEASE_LABELS = {
        'diabetes': 'Diabetes',
        'heart': 'Heart Disease',
        'kidney': 'Kidney Disease',
        'breast_cancer': 'Breast Cancer',
    }

    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='predictions')
    disease_type = models.CharField(max_length=50)
    input_data = models.JSONField()
    prediction_result = models.CharField(max_length=20)          # "High Risk" / "Low Risk"
    confidence_score = models.FloatField()                        # confidence in the predicted class (%)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def disease_label(self):
        return self.DISEASE_LABELS.get(self.disease_type, self.disease_type.title())

    @property
    def risk_probability(self):
        """Probability (%) that the patient has the disease."""
        if self.prediction_result == 'High Risk':
            return round(self.confidence_score, 2)
        return round(100 - self.confidence_score, 2)

    def __str__(self):
        return f"{self.patient.user.username} - {self.disease_type} - {self.prediction_result}"

class Appointment(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='appointments')
    prediction = models.ForeignKey(PredictionRecord, on_delete=models.SET_NULL, null=True, blank=True, related_name='appointments')
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    reason = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['appointment_date', 'appointment_time']

    def clean(self):
        if self.appointment_date and self.appointment_date < timezone.localdate():
            raise ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})

    def __str__(self):
        return f"{self.patient.full_name} - Dr. {self.doctor.full_name} - {self.appointment_date}"
