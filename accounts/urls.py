from django.urls import path
from . import views

urlpatterns = [
    # authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('redirect/', views.role_redirect_view, name='role_redirect'),
    path('password-reset/', views.password_reset_view, name='password_reset'),

    # patient
    path('patient-dashboard/', views.patient_dashboard_view, name='patient_dashboard'),
    path('health-assistant/', views.assistant_view, name='health_assistant'),
    path('health-assistant/reply/', views.assistant_reply_view, name='health_assistant_reply'),
    path('predictions/<int:prediction_id>/download/', views.prediction_pdf_view, name='prediction_pdf'),

    # admin
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('predictions/', views.predictions_view, name='predictions'),
    path('manage-patients/', views.manage_patients_view, name='manage_patients'),
    path('manage-doctors/', views.manage_doctors_view, name='manage_doctors'),
    path('edit-doctor/<int:doctor_id>/', views.edit_doctor_view, name='edit_doctor'),
    path('delete-doctor/<int:doctor_id>/', views.delete_doctor_view, name='delete_doctor'),
    path('add-doctor/', views.add_user_view, name='add_doctor'),
    path('add-patient/', views.add_patient_view, name='add_patient'),
    path('add-user/', views.add_user_view, name='add_user'),
    path('edit-patient/<int:patient_id>/', views.edit_patient_view, name='edit_patient'),
    path('delete-patient/<int:patient_id>/', views.delete_patient_view, name='delete_patient'),
    path('model-performance/', views.model_performance_view, name='model_performance'),
    path('feature-importance/', views.feature_importance_view, name='feature_importance'),

    # doctor
    path('doctor-dashboard/', views.doctor_dashboard_view, name='doctor_dashboard'),

    # appointments
    path('appointments/book/<int:prediction_id>/', views.book_appointment_view, name='book_appointment'),
    path('appointments/', views.patient_appointments_view, name='patient_appointments'),
    path('appointments/<int:appointment_id>/status/', views.update_appointment_status_view, name='update_appointment_status'),
]
