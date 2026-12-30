
from django.urls import path
from . import views

urlpatterns = [
    path(
        'staff/register/',
        views.staff_registration,
        name='staff_registration'
    ),
    path('hospital/login/', views.hospital_login, name='hospital_login'),

path(
    'ceo/register/',
    views.ceo_registration,
    name='ceo_registration'
),
path(
    'ceo/verify-mobile/',
    views.verify_ceo_mobile,
    name='verify_ceo_mobile'
),

path(
    'hospital/register/',
    views.hospital_registration,
    name='hospital_registration'
),
    path(
        'staff/login/',
        views.staff_login,
        name='staff_login'
    ),
    path(
    'staff/dashboard/',
    views.staff_login_success,
    name='staff_login_success'
),
path(
    'staff/treatment-history/',
    views.staff_treatment_history,
    name='staff_treatment_history'
),
path(
    'staff/logout/',
    views.staff_logout,
    name='staff_logout'
),
path('patients/', views.patient_list, name='patient_list'),
path('patients/add/', views.add_patient, name='add_patient'),
path(
    'ceo/staff-verification/',
    views.ceo_staff_verification,
    name='ceo_staff_verification'
),
path(
    'ceo/staff-directory/',
    views.hospital_staff_directory,
    name='hospital_staff_directory'
),
path(
    'patient-records/request/',
    views.request_patient_access,
    name='request_patient_access'
),
path(
    'patient-records/<int:access_request_id>/reports/<int:record_id>/view/',
    views.view_authorized_patient_report,
    name='view_authorized_patient_report'
),
path(
    'patient-records/<int:access_request_id>/consent-details/',
    views.view_consent_details,
    name='view_consent_details'
),
path(
    'patient-records/<int:access_request_id>/reports/<int:record_id>/download/',
    views.download_authorized_patient_report,
    name='download_authorized_patient_report'
),

path(
    'patient-records/<int:access_request_id>/reports/<int:record_id>/file/',
    views.serve_authorized_patient_report,
    name='serve_authorized_patient_report'
),
path(
    'medical-records/upload/',
    views.upload_medical_record,
    name='upload_medical_record'
),
path(
    'patient-records/<int:access_request_id>/upload/',
    views.upload_authorized_patient_record,
    name='upload_authorized_patient_record'
),
path(
    'patient-records/<int:access_request_id>/',
    views.view_authorized_patient_records,
    name='view_authorized_patient_records'
),
]
