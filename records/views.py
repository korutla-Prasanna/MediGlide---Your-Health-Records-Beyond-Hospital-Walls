
# ============================================================
# IMPORTS
# ============================================================

import re
import secrets
from datetime import timedelta
import sys

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseForbidden, FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from .models import HospitalCEO, HospitalCEOOTP

from .forms import (
    HospitalStaffLoginForm,
    HospitalStaffRegistrationForm,
    HospitalPatientForm,
    HospitalApplicationForm,
    MedicalRecordUploadForm,
)

from .models import (
    Hospital,
    HospitalApplication,
    HospitalStaff,
    HospitalAdministrator,
    HospitalPatient,
    PatientIdentity,
    PatientRecordAccess,
    PatientConsentOTP,
    PatientGuardian,
    PatientAccessAudit,
    ConsentPersonDetails,
    PatientVisit,
    MedicalRecord,
)


# ============================================================
# STAFF REGISTRATION
# ============================================================

def staff_registration(request):

    if request.method == 'POST':

        form = HospitalStaffRegistrationForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                user = form.save()

                HospitalStaff.objects.create(
                    user=user,
                    hospital=form.cleaned_data['hospital'],
                    employee_id=form.cleaned_data['employee_id'],
                    role=form.cleaned_data['role'],
                    designation=form.cleaned_data['designation'],
                    department=form.cleaned_data['department'],
                    phone_number=form.cleaned_data.get(
                        'phone_number', ''
                    ),
                    blood_group=form.cleaned_data['blood_group'] or 'Unknown',
                    verification_status='pending'
                )

            return render(
                request,
                'records/staff_registration.html',
                {
                    'form': HospitalStaffRegistrationForm(),
                    'registered': True
                }
            )

    else:
        form = HospitalStaffRegistrationForm()

    return render(
        request,
        'records/staff_registration.html',
        {'form': form}
    )


# ============================================================
# STAFF LOGIN
# ============================================================

def staff_login(request):

    if request.method == 'POST':

        form = HospitalStaffLoginForm(request.POST)

        if form.is_valid():

            hospital_identifier = (
                form.cleaned_data['hospital_identifier'].strip()
            )

            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            hospital = (
                Hospital.objects.filter(
                    hospital_id__iexact=hospital_identifier
                ).first()
                or Hospital.objects.filter(
                    email__iexact=hospital_identifier
                ).first()
            )

            if hospital is None:

                form.add_error(
                    None,
                    "Hospital not found. Check the Hospital ID or email."
                )

            else:

                user = authenticate(
                    request,
                    username=username,
                    password=password
                )

                if user is None:

                    form.add_error(
                        None,
                        "Invalid username or password."
                    )

                else:

                    administrator = HospitalAdministrator.objects.filter(
                        user=user,
                        hospital=hospital
                    ).first()

                    staff = HospitalStaff.objects.filter(
                        user=user,
                        hospital=hospital
                    ).first()

                    if administrator is None and staff is None:

                        form.add_error(
                            None,
                            "No account found for this hospital."
                        )

                    elif (
                        staff
                        and staff.verification_status != 'verified'
                    ):

                        form.add_error(
                            None,
                            "Your hospital employment is not verified."
                        )

                    elif not user.is_active:

                        form.add_error(
                            None,
                            "Your account is inactive."
                        )

                    else:

                        login(request, user)

                        return redirect('staff_login_success')

    else:
        form = HospitalStaffLoginForm()

    return render(
        request,
        'records/staff_login.html',
        {'form': form}
    )


# ============================================================
# STAFF / HOSPITAL DASHBOARD
# ============================================================

@login_required
def staff_login_success(request):

    administrator = HospitalAdministrator.objects.filter(
        user=request.user
    ).select_related(
        'hospital',
        'user'
    ).first()

    if administrator:

        hospital = administrator.hospital

        staff = HospitalStaff.objects.filter(
            user=request.user,
            hospital=hospital
        ).select_related(
            'user',
            'department'
        ).first()

    else:

        try:

            staff = HospitalStaff.objects.select_related(
                'hospital',
                'user',
                'department'
            ).get(user=request.user)

        except HospitalStaff.DoesNotExist:

            return redirect('staff_login')

        if staff.verification_status != 'verified':

            return redirect('staff_login')

        hospital = staff.hospital

        administrator = HospitalAdministrator.objects.filter(
            hospital=hospital
        ).select_related('user').first()

    staff_count = hospital.staff_members.count()
    department_count = hospital.departments.count()

    return render(
        request,
        'records/staff_login_success.html',
        {
            'staff': staff,
            'hospital': hospital,
            'administrator': administrator,
            'staff_count': staff_count,
            'department_count': department_count,
            'is_ceo': (
                administrator is not None
                and administrator.user_id == request.user.id
            ),
        }
    )
# ============================================================
# STAFF TREATMENT HISTORY
# ============================================================


# ============================================================
# STAFF TREATMENT HISTORY
# ============================================================

@login_required
def staff_treatment_history(request):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).select_related(
        'hospital',
        'department'
    ).first()

    if not staff:
        return HttpResponseForbidden(
            "Verified hospital staff access required."
        )

    visits = PatientVisit.objects.filter(
        attended_by=staff,
        hospital=staff.hospital
    ).select_related(
        'patient'
    ).order_by('-visit_date')

    return render(
        request,
        'records/staff_treatment_history.html',
        {
            'staff': staff,
            'hospital': staff.hospital,
            'visits': visits,
        }
    )

# ============================================================
# STAFF LOGOUT
# ============================================================

@login_required
def staff_logout(request):

    logout(request)

    return redirect('staff_login')


# ============================================================
# PATIENT LIST AND SEARCH
# ============================================================

@login_required
def patient_list(request):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).select_related('hospital').first()

    if not staff:

        return HttpResponseForbidden(
            "Verified hospital staff access required."
        )

    patients = HospitalPatient.objects.filter(
        hospital=staff.hospital
    ).order_by('-created_at')

    search_results = PatientIdentity.objects.none()

    search_performed = False
    search_error = ''

    patient_id = request.GET.get(
        'patient_id', ''
    ).strip()

    phone_number = request.GET.get(
        'phone_number', ''
    ).strip()

    full_name = request.GET.get(
        'full_name', ''
    ).strip()

    dob_value = request.GET.get(
        'date_of_birth', ''
    ).strip()

    if patient_id or phone_number or full_name or dob_value:

        search_performed = True

        if patient_id:

            search_results = PatientIdentity.objects.filter(
                patient_id__iexact=patient_id
            ).prefetch_related(
                'hospital_registrations__hospital'
            )

        elif phone_number and full_name:

            search_results = PatientIdentity.objects.filter(
                phone_number=phone_number,
                full_name__iexact=full_name
            ).prefetch_related(
                'hospital_registrations__hospital'
            )

        else:

            search_error = (
                'Enter a MediPassport ID, or provide both '
                'mobile number and patient name.'
            )

    return render(
        request,
        'records/patient_list.html',
        {
            'staff': staff,
            'patients': patients,
            'search_results': search_results,
            'search_performed': search_performed,
            'search_error': search_error,
            'search_values': {
                'patient_id': patient_id,
                'phone_number': phone_number,
                'full_name': full_name,
                'date_of_birth': dob_value,
            },
        }
    )


# ============================================================
# ADD PATIENT
# ============================================================

@login_required
def add_patient(request):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).select_related('hospital').first()

    if not staff:
        return HttpResponseForbidden(
            "Verified hospital staff access required."
        )

    if request.method == 'POST':

        form = HospitalPatientForm(request.POST)

        if form.is_valid():

            patient_data = form.cleaned_data

            # Check for an existing patient
            # with the same name and phone number.
            existing_patient = HospitalPatient.objects.filter(
                hospital=staff.hospital,
                full_name__iexact=patient_data['full_name'].strip(),
                phone_number=patient_data['phone_number']
            ).exists()

            if existing_patient:

                form.add_error(
                    None,
                    "Patient already exists with this name and phone number."
                )

            else:

                identity = PatientIdentity.objects.create(
                    full_name=patient_data['full_name'],
                    date_of_birth=patient_data['date_of_birth'],
                    gender=patient_data['gender'],
                    phone_number=patient_data['phone_number'],
                    email=patient_data['email'],
                    address=patient_data['address'],
                    blood_group=patient_data['blood_group'],
                    emergency_contact_name=patient_data[
                        'emergency_contact_name'
                    ],
                    emergency_contact_phone=patient_data[
                        'emergency_contact_phone'
                    ],
                    emergency_contact_relationship=patient_data[
                        'emergency_contact_relationship'
                    ]
                )

                patient = form.save(commit=False)

                patient.hospital = staff.hospital
                patient.identity = identity
                patient.patient_id = identity.patient_id

                patient.save()

                return redirect('staff_login_success')

    else:

        form = HospitalPatientForm()

    return render(
        request,
        'records/patient_form.html',
        {
            'form': form,
            'staff': staff,
        }
    )


# ============================================================
# CEO STAFF VERIFICATION
# ============================================================

@login_required
def ceo_staff_verification(request):

    administrator = HospitalAdministrator.objects.filter(
        user=request.user
    ).select_related('hospital').first()

    if not administrator:

        return HttpResponseForbidden(
            "Only the hospital CEO can access staff verification."
        )

    hospital = administrator.hospital

    if request.method == 'POST':

        staff_id = request.POST.get('staff_id')
        action = request.POST.get('action')

        staff = get_object_or_404(
            HospitalStaff,
            id=staff_id,
            hospital=hospital
        )

        if action == 'approve':

            staff.verification_status = 'verified'

        elif action == 'reject':

            staff.verification_status = 'rejected'

        else:

            return redirect('ceo_staff_verification')

        staff.save(update_fields=['verification_status'])

        return redirect('ceo_staff_verification')

    pending_staff = HospitalStaff.objects.filter(
        hospital=hospital,
        verification_status='pending'
    ).select_related(
        'user',
        'department'
    ).order_by('-created_at')

    return render(
        request,
        'records/ceo_staff_verification.html',
        {
            'hospital': hospital,
            'pending_staff': pending_staff,
        }
    )


# ============================================================
# HOSPITAL STAFF DIRECTORY
# ============================================================

@login_required
def hospital_staff_directory(request):

    administrator = HospitalAdministrator.objects.filter(
        user=request.user
    ).select_related('hospital').first()

    if not administrator:

        return HttpResponseForbidden(
            "Only the hospital CEO can access the staff directory."
        )

    hospital = administrator.hospital

    staff_members = HospitalStaff.objects.filter(
        hospital=hospital
    ).select_related(
        'user',
        'department'
    ).order_by(
        'role',
        'user__username'
    )

    return render(
        request,
        'records/hospital_staff_directory.html',
        {
            'hospital': hospital,
            'staff_members': staff_members,
            'administrator': administrator,
        }
    )


# ============================================================
# GENERATE CONSENT OTP
# ============================================================

def generate_consent_otp(
    access_request,
    channel='mobile',
    guardian=None,
    recipient=None
):
    if channel not in ('email', 'mobile'):
        raise ValueError("Invalid OTP method.")

    if channel == 'mobile' and not settings.DEBUG:
        raise ValueError("SMS service is not configured.")

    patient = access_request.patient

    if guardian:
        if (
            guardian.patient_id != patient.id
            or not guardian.is_authorized
            or not guardian.is_active
        ):
            raise ValueError("Guardian is not authorized.")

    if not recipient:
        if guardian:
            recipient = (
                guardian.email if channel == 'email'
                else guardian.phone_number
            )
        else:
            recipient = (
                patient.email if channel == 'email'
                else patient.phone_number
            )

    if not recipient:
        raise ValueError(f"No registered {channel} available.")

    recipient = recipient.strip()

    if channel == 'mobile':
        if not re.fullmatch(r'[6-9][0-9]{9}', recipient):
            raise ValueError("Enter a valid 10-digit mobile number.")

    elif channel == 'email':
        try:
            validate_email(recipient)
        except ValidationError:
            raise ValueError("Enter a valid email address.")

    
    # Generate OTP
    otp = f"{secrets.randbelow(1000000):06d}"

    sys.stderr.write(
        f"\nDEBUG CHECK: OTP FUNCTION EXECUTED | "
        f"CHANNEL={channel} | DEBUG={settings.DEBUG}\n"
    )
    sys.stderr.flush()


    # Invalidate previous OTPs
    PatientConsentOTP.objects.filter(
        access_request=access_request,
        is_used=False
    ).update(is_used=True)

    # Save hashed OTP
    PatientConsentOTP.objects.create(
        access_request=access_request,
        guardian=guardian,
        channel=channel,
        recipient=recipient,
        otp_hash=make_password(otp),
        expires_at=timezone.now() + timedelta(minutes=5)
    )

    # Send email OTP
    if channel == 'email':
        send_mail(
            subject="MediPassport - Consent OTP",
            message=(
                f"Your verification OTP is: {otp}\n"
                "This OTP expires in 5 minutes."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False
        )

    # Print mobile OTP in terminal only
    elif channel == 'mobile' and settings.DEBUG:
        sys.stderr.write(
            "\n========== MEDIPASSPORT OTP ==========\n"
            f"Mobile: {recipient}\n"
            f"OTP: {otp}\n"
            "Valid for 5 minutes\n"
            "======================================\n\n"
        )
        sys.stderr.flush()

    return True


def generate_ceo_otp(ceo):

    if not settings.DEBUG:
        raise ValueError("SMS service is not configured.")

    recipient = ceo.mobile_number.strip()

    if not re.fullmatch(r'[6-9][0-9]{9}', recipient):
        raise ValueError("Enter a valid 10-digit mobile number.")

    otp = f"{secrets.randbelow(1000000):06d}"

    HospitalCEOOTP.objects.filter(
        ceo=ceo,
        is_used=False
    ).update(is_used=True)

    HospitalCEOOTP.objects.create(
        ceo=ceo,
        otp_hash=make_password(otp),
        expires_at=timezone.now() + timedelta(minutes=5)
    )

    sys.stderr.write(
        "\n========== MEDIPASSPORT CEO OTP ==========\n"
        f"Mobile: {recipient}\n"
        f"OTP: {otp}\n"
        "Valid for 5 minutes\n"
        "==========================================\n\n"
    )
    sys.stderr.flush()

    return True


def verify_ceo_otp(ceo, entered_otp):

    otp_record = HospitalCEOOTP.objects.filter(
        ceo=ceo,
        is_used=False
    ).order_by('-created_at').first()

    if not otp_record:
        return False, "No active OTP found. Please request a new OTP."

    if timezone.now() > otp_record.expires_at:
        otp_record.is_used = True
        otp_record.save(update_fields=['is_used'])
        return False, "OTP has expired. Please request a new OTP."

    if otp_record.attempts >= otp_record.max_attempts:
        otp_record.is_used = True
        otp_record.save(update_fields=['is_used'])
        return False, "Maximum OTP attempts reached. Request a new OTP."

    otp_record.attempts += 1

    if not check_password(entered_otp, otp_record.otp_hash):
        if otp_record.attempts >= otp_record.max_attempts:
            otp_record.is_used = True

        otp_record.save(update_fields=['attempts', 'is_used'])

        return False, "Incorrect OTP. Please try again."

    # OTP verified successfully
    otp_record.is_used = True
    otp_record.verified_at = timezone.now()

    otp_record.save(
        update_fields=['is_used', 'verified_at']
    )

    ceo.mobile_verified = True
    ceo.save(update_fields=['mobile_verified'])

    return True, "CEO mobile verification successful."

def ceo_registration(request):

    # A hospital application draft must exist first.
    draft_id = request.session.get(
        'draft_hospital_application_id'
    )

    application = HospitalApplication.objects.filter(
        id=draft_id,
        status='draft'
    ).first()

    if not application:
        return redirect('hospital_registration')

    if request.method == 'POST':

        mode = request.POST.get('mode')
        mobile = request.POST.get('mobile_number', '').strip()

        if not re.fullmatch(r'[6-9][0-9]{9}', mobile):
            return render(
                request,
                'records/ceo_registration.html',
                {
                    'error': 'Enter a valid 10-digit Indian mobile number.'
                }
            )

        if mode == 'new':

            ceo_name = request.POST.get('ceo_name', '').strip()
            designation = request.POST.get('designation', '').strip()
            email = request.POST.get('email', '').strip().lower()

            if not ceo_name or not designation:
                return render(
                    request,
                    'records/ceo_registration.html',
                    {
                        'error': 'Enter the CEO name and designation.'
                    }
                )

            if HospitalCEO.objects.filter(
                mobile_number=mobile
            ).exists():
                return render(
                    request,
                    'records/ceo_registration.html',
                    {
                        'error': 'This mobile number is already registered. Select Continue with Existing CEO.'
                    }
                )

            ceo = HospitalCEO.objects.create(
                ceo_name=ceo_name,
                designation=designation,
                email=email,
                mobile_number=mobile,
                mobile_verified=False
            )

        elif mode == 'existing':

            ceo = HospitalCEO.objects.filter(
                mobile_number=mobile
            ).first()

            if not ceo:
                return render(
                    request,
                    'records/ceo_registration.html',
                    {
                        'error': 'No CEO account found with this mobile number. Register as a new CEO first.'
                    }
                )

        else:
            return render(
                request,
                'records/ceo_registration.html',
                {
                    'error': 'Please select a valid CEO registration option.'
                }
            )

        try:
            generate_ceo_otp(ceo)

        except Exception as e:
            return render(
                request,
                'records/ceo_registration.html',
                {
                    'error': str(e)
                }
            )

        request.session['pending_hospital_ceo_id'] = ceo.id

        return render(
            request,
            'records/ceo_verify_otp.html',
            {
                'mobile': ceo.mobile_number
            }
        )

    return render(
        request,
        'records/ceo_registration.html'
    )




def verify_ceo_mobile(request):

    if request.method != 'POST':
        return redirect('ceo_registration')

    ceo_id = request.session.get(
        'pending_hospital_ceo_id'
    )

    draft_id = request.session.get(
        'draft_hospital_application_id'
    )

    ceo = HospitalCEO.objects.filter(
        id=ceo_id
    ).first()

    application = HospitalApplication.objects.filter(
        id=draft_id,
        status='draft'
    ).first()

    if not ceo or not application:
        request.session.pop(
            'pending_hospital_ceo_id',
            None
        )

        return redirect('hospital_registration')

    entered_otp = request.POST.get(
        'otp',
        ''
    ).strip()

    success, message = verify_ceo_otp(
        ceo,
        entered_otp
    )

    if not success:
        return render(
            request,
            'records/ceo_verify_otp.html',
            {
                'error': message,
                'mobile': ceo.mobile_number
            }
        )

    # Attach the verified CEO to the saved hospital application.
    application.ceo = ceo
    application.ceo_name = ceo.ceo_name
    application.ceo_email = ceo.email
    application.ceo_phone = ceo.mobile_number
    application.status = 'pending'

    application.save(
        update_fields=[
            'ceo',
            'ceo_name',
            'ceo_email',
            'ceo_phone',
            'status'
        ]
    )

    # Clear temporary session information.
    request.session.pop(
        'pending_hospital_ceo_id',
        None
    )

    request.session.pop(
        'draft_hospital_application_id',
        None
    )

    return render(
        request,
        'records/hospital_success.html',
        {
            'application': application
        }
    )





# ============================================================
# VERIFY CONSENT OTP
# ============================================================

def verify_consent_otp(
    access_request,
    submitted_otp,
    guardian=None
):

    otp_record = PatientConsentOTP.objects.filter(
        access_request=access_request,
        guardian=guardian,
        channel=access_request.consent_method,
        is_used=False
    ).order_by('-created_at').first()

    if not otp_record:

        return False, "No active OTP found."

    if timezone.now() >= otp_record.expires_at:

        otp_record.is_used = True

        otp_record.save(
            update_fields=['is_used']
        )

        return False, "OTP expired."

    if otp_record.attempts >= otp_record.max_attempts:

        otp_record.is_used = True

        otp_record.save(
            update_fields=['is_used']
        )

        return False, "Maximum attempts reached."

    otp_record.attempts += 1

    if not check_password(
        submitted_otp.strip(),
        otp_record.otp_hash
    ):

        if otp_record.attempts >= otp_record.max_attempts:

            otp_record.is_used = True

        otp_record.save(
            update_fields=[
                'attempts',
                'is_used'
            ]
        )

        return False, "Incorrect OTP."

    otp_record.is_used = True
    otp_record.verified_at = timezone.now()

    otp_record.save(
        update_fields=[
            'attempts',
            'is_used',
            'verified_at'
        ]
    )

    return True, "OTP verified successfully."


# ============================================================
# REQUEST PATIENT ACCESS
# ============================================================


@login_required
def request_patient_access(request):

    sys.stderr.write("\nMEDIPASSPORT: REQUEST ACCESS VIEW STARTED\n")
    sys.stderr.flush()

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).select_related('hospital').first()

    if not staff:
        return HttpResponseForbidden(
            "Verified medical professional access required."
        )

    error = ''
    success = ''
    otp_sent = False
    otp_verified = False

    patient_id_value = request.GET.get(
    'patient_id', ''
    ).strip()

    approved_access_request_id = None
    if request.method == 'POST':

        action = request.POST.get('action')
        print("DEBUG: POST RECEIVED | ACTION =", action, flush=True)

        # VERIFY OTP
        if action == 'verify_otp':

            pending_id = request.session.get(
                f'pending_patient_access_{request.user.id}'
            )

            access_request = PatientRecordAccess.objects.filter(
                id=pending_id,
                requested_by=staff,
                status='pending'
            ).first()

            if not access_request:
                error = "No pending OTP request found."

            else:
                otp_record = PatientConsentOTP.objects.filter(
                    access_request=access_request,
                    is_used=False
                ).order_by('-created_at').first()

                if not otp_record:
                    error = "No active OTP found."

                else:
                    valid, message = verify_consent_otp(
                        access_request,
                        request.POST.get('otp', ''),
                        guardian=otp_record.guardian
                    )

                    if valid:
                        consent_type = request.session.get(
                          f'pending_consent_type_{request.user.id}'
)

                        otp_record = PatientConsentOTP.objects.filter(
                           access_request=access_request,
                           is_used=True
                        ).order_by('-verified_at').first()

                        if consent_type == 'guardian':

                            person_name = access_request.guardian_name
                            relationship = access_request.guardian_relationship
                            phone_number = (
                                otp_record.recipient
                                if otp_record and otp_record.channel == 'mobile'
                                else ''
                          )

                        else:

                            person_name = access_request.patient.full_name
                            relationship = ''
                            phone_number = access_request.patient.phone_number

                        ConsentPersonDetails.objects.update_or_create(
    access_request=access_request,
    defaults={
        'consent_type': consent_type,
        'person_name': person_name,
        'phone_number': phone_number,
        'relationship': relationship,
        'verified_at': timezone.now(),
    }
)

                        access_request.status = 'approved'
                        access_request.approved_at = timezone.now()

                        access_request.save(
                            update_fields=['status', 'approved_at']
                        )

                        request.session[
                            f'active_patient_access_{request.user.id}'
                        ] = access_request.id

                        request.session.pop(
                            f'pending_patient_access_{request.user.id}',
                            None
                        )
                        request.session.pop(
    f'pending_consent_type_{request.user.id}',
    None
)

                        PatientAccessAudit.objects.create(
                            patient=access_request.patient,
                            access_request=access_request,
                            performed_by=staff,
                            action='approved',
                            details="Consent OTP successfully verified."
                        )

                        otp_verified = True
                        approved_access_request_id = access_request.id

                        success = (
                            "OTP verified successfully. "
                            "Patient access approved."
                        )

                    else:
                        error = message

        # SEND OTP
        elif action == 'send_otp':

            access_request = None

            patient_id_value = request.POST.get(
                'patient_id', ''
            ).strip()

            consent_type = request.POST.get(
                'consent_type', 'guardian'
            )

            channel = request.POST.get(
                'otp_method', 'mobile'
            ).strip().lower()

            contact = request.POST.get(
                'contact', ''
            ).strip()

            guardian_name = request.POST.get(
                'guardian_name', ''
            ).strip()

            guardian_relationship = request.POST.get(
                'guardian_relationship', ''
            ).strip()

            try:

                sys.stderr.write(
                    f"\nMEDIPASSPORT: SEND OTP ACTION, CHANNEL={channel}\n"
                )
                sys.stderr.flush()

                patient = HospitalPatient.objects.get(
                    patient_id__iexact=patient_id_value
                )

                if channel not in ('mobile', 'email'):
                    raise ValueError("Invalid OTP method.")

                if consent_type not in ('patient', 'guardian'):
                    raise ValueError("Invalid consent type.")

                if channel == 'mobile':
                    if not re.fullmatch(r'[6-9][0-9]{9}', contact):
                        raise ValueError(
                            "Enter a valid 10-digit mobile number."
                        )

                else:
                    try:
                        validate_email(contact)
                    except ValidationError:
                        raise ValueError(
                            "Enter a valid email address."
                        )

                # Check patient's registered contact
                if consent_type == 'patient':

                    registered_contact = (
                        patient.phone_number if channel == 'mobile'
                        else patient.email
                    )

                    if contact.lower() != registered_contact.lower():
                        raise ValueError(
                            "Enter the patient's registered contact."
                        )

                # Validate guardian details
                elif consent_type == 'guardian':

                    if not guardian_name or not guardian_relationship:
                        raise ValueError(
                            "Enter guardian name and relationship."
                        )

                # Create access request
                access_request = PatientRecordAccess.objects.create(
                    patient=patient,
                    requested_by=staff,
                    consent_method=channel,
                    guardian_name=(
                        guardian_name
                        if consent_type == 'guardian' else ''
                    ),
                    guardian_relationship=(
                        guardian_relationship
                        if consent_type == 'guardian' else ''
                    )
                )
                print("DEBUG: ABOUT TO CALL GENERATE_CONSENT_OTP", flush=True)

                # Generate and print OTP
                generate_consent_otp(
                    access_request,
                    channel=channel,
                    guardian=None,
                    recipient=contact
                )

                # Record audit history
                PatientAccessAudit.objects.create(
                    patient=patient,
                    access_request=access_request,
                    performed_by=staff,
                    action='requested',
                    details=(
                        f"{consent_type.title()} consent requested. "
                        "OTP generated."
                    )
                )

                # Store pending request
                request.session[
                    f'pending_patient_access_{request.user.id}'
                ] = access_request.id
                request.session[
    f'pending_consent_type_{request.user.id}'
] = consent_type

                otp_sent = True

                if channel == 'mobile':
                    success = "Consent OTP generated successfully."

                else:
                    success = (
                        "OTP sent successfully to the entered email address."
                    )

            except HospitalPatient.DoesNotExist:

                error = (
                    "Patient not found. Check the MediPassport ID."
                )

            except ValueError as e:

                error = str(e)

            except Exception as e:

                if access_request is not None:
                    access_request.delete()

                sys.stderr.write(
                    f"\nMEDIPASSPORT OTP ERROR: {str(e)}\n"
                )
                sys.stderr.flush()

                error = f"Unable to generate OTP: {str(e)}"

    return render(
        request,
        'records/request_patient_access.html',
        {
            'staff': staff,
            'error': error,
            'success': success,
            'otp_sent': otp_sent,
            'otp_verified': otp_verified,
            'patient_id_value': patient_id_value,
            'approved_access_request_id': approved_access_request_id,
        }
    )
@login_required
def view_consent_details(request, access_request_id):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).first()

    if not staff:
        return HttpResponseForbidden(
            "Verified medical professional access required."
        )

    access_request = PatientRecordAccess.objects.filter(
        id=access_request_id,
        requested_by=staff,
        status='approved'
    ).first()

    if not access_request:
        return HttpResponseForbidden(
            "You are not authorized to view these consent details."
        )

    consent_details = ConsentPersonDetails.objects.filter(
        access_request=access_request
    ).first()

    if not consent_details:
        return HttpResponseForbidden(
            "Consent details are not available."
        )

    return render(
        request,
        'records/consent_details.html',
        {
            'consent_details': consent_details,
            'access_request': access_request,
        }
    )



# ============================================================
# VIEW AUTHORIZED PATIENT RECORDS
# ============================================================

@login_required
def view_authorized_patient_records(request, access_request_id):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).first()

    if not staff:

        return HttpResponseForbidden(
            "Verified medical professional access required."
        )

    active_access_key = (
        f"active_patient_access_{request.user.id}"
    )

    if request.session.get(active_access_key) != access_request_id:

        return HttpResponseForbidden(
            "Please verify patient consent again."
        )

    access_request = PatientRecordAccess.objects.filter(
        id=access_request_id,
        requested_by=staff,
        status='approved'
    ).select_related('patient').first()

    if not access_request:

        request.session.pop(active_access_key, None)

        return HttpResponseForbidden(
            "Patient record access is not available. "
            "Please request access again."
        )

    patient = access_request.patient

    visits = PatientVisit.objects.filter(
        patient=patient
    ).select_related(
        'hospital',
        'attended_by'
    ).order_by('-visit_date')

    reports = MedicalRecord.objects.filter(
        patient=patient
    ).select_related(
        'hospital',
        'visit',
        'uploaded_by'
    ).order_by('-uploaded_at')

    access_history = PatientAccessAudit.objects.filter(
        patient=patient,
        action='approved'
    ).select_related(
        'performed_by',
        'performed_by__hospital'
    ).order_by('-performed_at')

    PatientAccessAudit.objects.create(
        patient=patient,
        access_request=access_request,
        performed_by=staff,
        action='viewed',
        details="Patient medical records page viewed."
    )

    return render(
        request,
        'records/authorized_patient_records.html',
        {
            'staff': staff,
            'patient': patient,
            'visits': visits,
            'reports': reports,
            'access_request': access_request,
            'access_history': access_history,
        }
    )


# ============================================================
# DOWNLOAD AUTHORIZED PATIENT REPORT
# ============================================================

@login_required
def download_authorized_patient_report(
    request,
    access_request_id,
    record_id
):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).first()

    if not staff:

        return HttpResponseForbidden(
            "Verified medical professional access required."
        )

    active_access_key = (
        f"active_patient_access_{request.user.id}"
    )

    if request.session.get(active_access_key) != access_request_id:

        return HttpResponseForbidden(
            "Please verify patient consent again."
        )

    access_request = PatientRecordAccess.objects.filter(
        id=access_request_id,
        requested_by=staff,
        status='approved'
    ).select_related('patient').first()

    if not access_request:

        return HttpResponseForbidden(
            "Patient record access is not available."
        )

    report = MedicalRecord.objects.filter(
        id=record_id,
        patient=access_request.patient
    ).first()

    if not report or not report.report_file:

        return HttpResponseForbidden(
            "Requested medical report is unavailable."
        )

    PatientAccessAudit.objects.create(
        patient=access_request.patient,
        access_request=access_request,
        performed_by=staff,
        action='downloaded',
        details=(
            f"Medical report downloaded. Report ID: {report.id}"
        )
    )

    filename = report.report_file.name.split('/')[-1]

    return FileResponse(
        report.report_file.open('rb'),
        as_attachment=True,
        filename=filename
    )


# ============================================================
# VIEW AUTHORIZED PATIENT REPORT
# ============================================================

@login_required
def view_authorized_patient_report(
    request,
    access_request_id,
    record_id
):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).first()

    if not staff:
        return HttpResponseForbidden(
            "Verified medical professional access required."
        )

    active_access_key = (
        f"active_patient_access_{request.user.id}"
    )

    if request.session.get(active_access_key) != access_request_id:
        return HttpResponseForbidden(
            "Please verify patient consent again."
        )

    access_request = PatientRecordAccess.objects.filter(
        id=access_request_id,
        requested_by=staff,
        status='approved'
    ).select_related('patient').first()

    if not access_request:
        return HttpResponseForbidden(
            "Patient record access is not available."
        )

    report = MedicalRecord.objects.filter(
        id=record_id,
        patient=access_request.patient
    ).first()

    if not report or not report.report_file:
        return HttpResponseForbidden(
            "Requested medical report is unavailable."
        )

    PatientAccessAudit.objects.create(
        patient=access_request.patient,
        access_request=access_request,
        performed_by=staff,
        action='viewed',
        details=f"Medical report viewed. Report ID: {report.id}"
    )

    return render(
        request,
        'records/view_medical_report.html',
        {
            'report': report,
            'access_request': access_request,
            'access_request_id': access_request_id,
        }
    )


@xframe_options_sameorigin
@login_required
def serve_authorized_patient_report(
    request,
    access_request_id,
    record_id
):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).first()

    if not staff:
        return HttpResponseForbidden(
            "Verified medical professional access required."
        )

    active_access_key = (
        f"active_patient_access_{request.user.id}"
    )

    if request.session.get(active_access_key) != access_request_id:
        return HttpResponseForbidden(
            "Please verify patient consent again."
        )

    access_request = PatientRecordAccess.objects.filter(
        id=access_request_id,
        requested_by=staff,
        status='approved'
    ).first()

    if not access_request:
        return HttpResponseForbidden(
            "Patient record access is not available."
        )

    report = MedicalRecord.objects.filter(
        id=record_id,
        patient=access_request.patient
    ).first()

    if not report or not report.report_file:
        return HttpResponseForbidden(
            "Requested medical report is unavailable."
        )

    filename = report.report_file.name.split('/')[-1]

    extension = filename.lower().rsplit('.', 1)[-1]

    allowed_types = {
        'pdf': 'application/pdf',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
    }

    content_type = allowed_types.get(extension)

    if not content_type:
        return HttpResponseForbidden(
            "This report format cannot be viewed."
        )

    response = FileResponse(
        report.report_file.open('rb'),
        as_attachment=False,
        filename=filename,
        content_type=content_type
    )

    response['X-Content-Type-Options'] = 'nosniff'

    return response


# ============================================================
# UPLOAD MEDICAL RECORD
# ============================================================

@login_required
def upload_medical_record(request):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).select_related('hospital').first()

    if not staff:

        return HttpResponseForbidden(
            "Verified hospital staff access required."
        )

    form = MedicalRecordUploadForm(
        request.POST or None,
        request.FILES or None
    )

    form.fields['patient'].queryset = HospitalPatient.objects.filter(
        hospital=staff.hospital
    )

    form.fields['existing_visit'].queryset = PatientVisit.objects.filter(
        hospital=staff.hospital
    ).select_related(
        'patient'
    ).order_by('-visit_date')

    if request.method == 'POST':

        patient_id = request.POST.get('patient')

        if patient_id:

            form.fields['existing_visit'].queryset = (
                PatientVisit.objects.filter(
                    hospital=staff.hospital,
                    patient_id=patient_id
                ).select_related(
                    'patient'
                ).order_by('-visit_date')
            )

        else:

            form.fields['existing_visit'].queryset = (
                PatientVisit.objects.none()
            )

        if form.is_valid():

            patient = form.cleaned_data['patient']

            existing_visit = form.cleaned_data['existing_visit']

            try:

                with transaction.atomic():

                    if existing_visit:

                        visit = existing_visit

                    else:

                        visit = PatientVisit.objects.create(
                            patient=patient,
                            hospital=staff.hospital,
                            attended_by=staff,
                            visit_type=form.cleaned_data['visit_type'],
                            visit_date=timezone.now(),
                            diagnosis=form.cleaned_data['diagnosis'],
                            treatment_notes=form.cleaned_data[
                                'treatment_notes'
                            ]
                        )

                    medical_record = form.save(commit=False)

                    medical_record.patient = patient
                    medical_record.hospital = staff.hospital
                    medical_record.uploaded_by = staff
                    medical_record.visit = visit

                    medical_record.save()

                return render(
                    request,
                    'records/upload_medical_record.html',
                    {
                        'form': MedicalRecordUploadForm(),
                        'success': (
                            'Medical report uploaded and linked '
                            'to the visit successfully.'
                        )
                    }
                )

            except Exception:

                form.add_error(
                    None,
                    'Unable to upload the medical report. Please try again.'
                )

    return render(
        request,
        'records/upload_medical_record.html',
        {'form': form}
    )

@login_required
def upload_authorized_patient_record(request, access_request_id):

    staff = HospitalStaff.objects.filter(
        user=request.user,
        verification_status='verified'
    ).select_related('hospital').first()

    if not staff:
        return HttpResponseForbidden(
            "Verified hospital staff access required."
        )

    access_request = PatientRecordAccess.objects.filter(
        id=access_request_id,
        requested_by=staff,
        status='approved'
    ).select_related('patient').first()

    if not access_request:
        return HttpResponseForbidden(
            "You are not authorized to upload records for this patient."
        )

    active_access_key = (
        f'active_patient_access_{request.user.id}'
    )

    if request.session.get(active_access_key) != access_request.id:
        return HttpResponseForbidden(
            "Patient access has expired. Request access again."
        )

    patient = access_request.patient

    form = MedicalRecordUploadForm(
        request.POST or None,
        request.FILES or None
    )

    # Automatically select the authorized patient.
    form.fields['patient'].queryset = HospitalPatient.objects.filter(
        id=patient.id
    )

    form.fields['existing_visit'].queryset = PatientVisit.objects.filter(
        hospital=staff.hospital,
        patient=patient
    ).select_related('patient').order_by('-visit_date')

    if request.method == 'POST':

        # Do not allow the submitted form to select another patient.
        form.data = request.POST.copy()
        form.data['patient'] = str(patient.id)

        if form.is_valid():

            existing_visit = form.cleaned_data['existing_visit']

            try:
                with transaction.atomic():

                    if existing_visit:
                        visit = existing_visit

                    else:
                        visit = PatientVisit.objects.create(
                            patient=patient,
                            hospital=staff.hospital,
                            attended_by=staff,
                            visit_type=form.cleaned_data['visit_type'],
                            visit_date=timezone.now(),
                            diagnosis=form.cleaned_data['diagnosis'],
                            treatment_notes=form.cleaned_data[
                                'treatment_notes'
                            ]
                        )

                    medical_record = form.save(commit=False)

                    medical_record.patient = patient
                    medical_record.hospital = staff.hospital
                    medical_record.uploaded_by = staff
                    medical_record.visit = visit

                    medical_record.save()

                return render(
                    request,
                    'records/upload_medical_record.html',
                    {
                        'form': MedicalRecordUploadForm(),
                        'success': (
                            'Medical report uploaded successfully '
                            'for the authorized patient.'
                        ),
                        'patient': patient,
                        'access_request': access_request,
                    }
                )

            except Exception:
                form.add_error(
                    None,
                    'Unable to upload the medical report. Please try again.'
                )

    return render(
        request,
        'records/upload_medical_record.html',
        {
            'form': form,
            'patient': patient,
            'access_request': access_request,
        }
    )


# ============================================================
# HOSPITAL REGISTRATION
# ============================================================


def hospital_registration(request):

    duplicate_phone = False

    if request.method == 'POST':

        form = HospitalApplicationForm(
            request.POST,
            request.FILES
        )

        # CEO details will be added after OTP verification.
        for field_name in ('ceo_name', 'ceo_email', 'ceo_phone'):
            form.fields[field_name].required = False

        if form.is_valid():

            duplicate_phone = getattr(
                form,
                'duplicate_phone',
                False
            )

            if duplicate_phone:
                return render(
                    request,
                    'records/hospital_registration.html',
                    {
                        'form': form,
                        'duplicate_phone': True,
                    }
                )

            # Save hospital information as a draft.
            application = form.save(commit=False)

            application.ceo = None
            application.ceo_name = ''
            application.ceo_email = ''
            application.ceo_phone = ''
            application.status = 'draft'

            application.save()

            # Remember this draft while CEO verification happens.
            request.session['draft_hospital_application_id'] = (
                application.id
            )

            return redirect('ceo_registration')

    else:

        form = HospitalApplicationForm()

        for field_name in ('ceo_name', 'ceo_email', 'ceo_phone'):
            form.fields[field_name].required = False

    return render(
        request,
        'records/hospital_registration.html',
        {
            'form': form,
            'duplicate_phone': duplicate_phone,
        }
    )




# ============================================================
# HOSPITAL LOGIN
# ============================================================

def hospital_login(request):

    if request.method == 'POST':

        email = request.POST.get(
            'email', ''
        ).strip()

        password = request.POST.get(
            'password', ''
        )

        hospital = Hospital.objects.filter(
            email__iexact=email
        ).first()

        if hospital is None:

            return render(
                request,
                'records/hospital_login.html',
                {
                    'error': 'Invalid hospital email or password.'
                }
            )

        if hospital.registration_status != 'approved':

            return render(
                request,
                'records/hospital_login.html',
                {
                    'error': (
                        'Your hospital registration '
                        'is not approved yet.'
                    )
                }
            )

        if not hospital.check_hospital_password(password):

            return render(
                request,
                'records/hospital_login.html',
                {
                    'error': 'Invalid hospital email or password.'
                }
            )

        username = f"hospital_{hospital.hospital_id}"

        user = User.objects.filter(
            username=username,
            is_active=True,
            is_staff=True,
            is_superuser=False
        ).first()

        if user is None:

            return render(
                request,
                'records/hospital_login.html',
                {
                    'error': (
                        'Hospital administration account not found.'
                    )
                }
            )

        login(
            request,
            user,
            backend='django.contrib.auth.backends.ModelBackend'
        )

        return redirect('/admin/')

    return render(
        request,
        'records/hospital_login.html'
    )
