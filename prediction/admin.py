from django.contrib import admin
from .models import PredictionRecord


@admin.register(PredictionRecord)
class PredictionRecordAdmin(admin.ModelAdmin):
    list_display = ['patient', 'disease_type', 'prediction_result', 'confidence_score', 'created_at']
    list_filter = ['disease_type', 'prediction_result']
