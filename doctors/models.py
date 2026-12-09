from django.db import models

from accounts.models import CustomUser


class DoctorProfile(models.Model):
    SPECIALTY_CHOICES = (
        ('Diabetes', 'Diabetes Specialist'),
        ('Heart Disease', 'Cardiologist'),
        ('Kidney Disease', 'Nephrologist'),
        ('Breast Cancer', 'Breast Oncology Specialist'),
    )

    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='doctorprofile')
    full_name = models.CharField(max_length=100)
    specialty = models.CharField(max_length=50, choices=SPECIALTY_CHOICES)
    phone = models.CharField(max_length=15, blank=True)
    qualification = models.CharField(max_length=150, blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    photo = models.ImageField(upload_to='doctor_photos/', blank=True, null=True)

    def __str__(self):
        return f"Dr. {self.full_name} - {self.specialty}"
