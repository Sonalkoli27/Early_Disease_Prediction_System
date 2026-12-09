from django.db import models
from accounts.models import CustomUser


class PatientProfile(models.Model):
    """Personal details of a patient. Created at registration time."""

    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female')]

    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='patientprofile')
    full_name = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    phone = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.full_name} ({self.user.username})"
