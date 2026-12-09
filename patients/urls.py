from django.urls import path
from . import views

urlpatterns = [
    path('diabetes-check/', views.diabetes_form_view, name='diabetes_form'),
    path('heart-check/', views.heart_form_view, name='heart_form'),
    path('kidney-check/', views.kidney_form_view, name='kidney_form'),
    path('breast-cancer-check/', views.breast_cancer_form_view, name='breast_cancer_form'),
]
