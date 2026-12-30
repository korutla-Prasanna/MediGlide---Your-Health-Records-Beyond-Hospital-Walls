from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.contrib.auth.hashers import make_password, check_password



import uuid
mobile_number_validator = RegexValidator(
    regex=r'^[6-9][0-9]{9}$',
    message="Enter a valid 10-digit Indian mobile number."
)


class Hospital(models.Model):

    hospital_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )
    registration_status = models.CharField(
    max_length=20,
    choices=[
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ],
    default='pending'
)
    hospital_password = models.CharField(
    max_length=128,
    blank=True,
    editable=False
)

    hospital_name = models.CharField(max_length=200)

    hospital_address = models.TextField()

    phone_number = models.CharField(
    max_length=10,
    validators=[mobile_number_validator]
)

    email = models.EmailField(unique=True)
        # Hospital Services

    emergency_24_7 = models.BooleanField(default=False)

    ambulance_support = models.BooleanField(default=False)

    icu_support = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    def set_hospital_password(self, password):
     self.hospital_password = make_password(password)

    def check_hospital_password(self, password):
      return check_password(password, self.hospital_password)

    def save(self, *args, **kwargs):
        if not self.hospital_id:
            self.hospital_id = "HSP-" + uuid.uuid4().hex[:8].upper()
    
        super().save(*args, **kwargs)

    def __str__(self):
        return self.hospital_name
class HospitalAdministrator(models.Model):

    hospital = models.OneToOneField(
        Hospital,
        on_delete=models.CASCADE,
        related_name='administrator'
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='hospital_administrator'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.hospital.hospital_name}"
class Department(models.Model):

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='departments'
    )

    department_name = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('hospital', 'department_name')

    def __str__(self):
        return f"{self.department_name} - {self.hospital.hospital_name}"        


class HospitalStaff(models.Model):

    ROLE_CHOICES = [
        ('doctor', 'Doctor'),
        ('nurse', 'Nurse'),
        ('lab_technician', 'Lab Technician'),
        ('pharmacist', 'Pharmacist'),
        ('other', 'Other Staff'),
    ]

    VERIFICATION_CHOICES = [
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='staff_members'
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    employee_id = models.CharField(max_length=50)

    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES
    )

    designation = models.CharField(max_length=100)

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    phone_number = models.CharField(
    max_length=10,
    validators=[mobile_number_validator]
)
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('Unknown', 'Unknown'),
    ]

    blood_group = models.CharField(
        max_length=10,
        choices=BLOOD_GROUP_CHOICES,
        default='Unknown'
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_CHOICES,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['hospital', 'employee_id'],
                name='unique_employee_per_hospital'
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.hospital.hospital_name}"
class HospitalPatient(models.Model):

    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]

    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('Unknown', 'Unknown'),
    ]
    identity = models.ForeignKey(
    'PatientIdentity',
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    related_name='hospital_registrations'
)

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='patients'
    )

    patient_id = models.CharField(
    max_length=20,
    editable=False
)

    full_name = models.CharField(max_length=150)

    date_of_birth = models.DateField()

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    phone_number = models.CharField(
    max_length=10,
    validators=[mobile_number_validator]
)

    email = models.EmailField(blank=True)

    address = models.TextField()

    blood_group = models.CharField(
        max_length=10,
        choices=BLOOD_GROUP_CHOICES,
        default='Unknown'
    )

    emergency_contact_name = models.CharField(max_length=150)

    emergency_contact_phone = models.CharField(max_length=15)

    emergency_contact_relationship = models.CharField(max_length=50)

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
      if self.identity:
        self.patient_id = self.identity.patient_id
      elif not self.patient_id:
        self.patient_id = "MP-" + uuid.uuid4().hex[:12].upper()

      super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.patient_id} - {self.full_name}"
# Create your models here.
class PatientGuardian(models.Model):

    patient = models.ForeignKey(
        HospitalPatient,
        on_delete=models.CASCADE,
        related_name='guardians'
    )

    full_name = models.CharField(max_length=150)

    relationship = models.CharField(max_length=50)

    phone_number = models.CharField(max_length=15)

    email = models.EmailField()

    is_authorized = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} - {self.patient.patient_id}"


class PatientVisit(models.Model):

    VISIT_TYPE_CHOICES = [
        ('consultation', 'Consultation'),
        ('emergency', 'Emergency'),
        ('follow_up', 'Follow-up'),
        ('laboratory', 'Laboratory'),
        ('other', 'Other'),
    ]

    patient = models.ForeignKey(
        HospitalPatient,
        on_delete=models.CASCADE,
        related_name='medical_visits'
    )

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='patient_visits'
    )

    attended_by = models.ForeignKey(
        HospitalStaff,
        on_delete=models.PROTECT,
        related_name='attended_visits'
    )

    visit_type = models.CharField(
        max_length=30,
        choices=VISIT_TYPE_CHOICES
    )

    visit_date = models.DateTimeField()
    diagnosis = models.TextField(blank=True)
    treatment_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient.patient_id} - {self.hospital}"


class MedicalRecord(models.Model):

    patient = models.ForeignKey(
        HospitalPatient,
        on_delete=models.CASCADE,
        related_name='medical_records'
    )

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='medical_records'
    )

    visit = models.ForeignKey(
        PatientVisit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports'
    )

    uploaded_by = models.ForeignKey(
        HospitalStaff,
        on_delete=models.PROTECT,
        related_name='uploaded_medical_records'
    )

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    report_file = models.FileField(
        upload_to='medical_reports/%Y/%m/'
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.patient.patient_id}"

class PatientRecordAccess(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('denied', 'Denied'),
        ('expired', 'Expired'),
    ]

    CONSENT_METHOD_CHOICES = [
        ('email', 'Email OTP'),
        ('mobile', 'Mobile OTP'),
    ]

    patient = models.ForeignKey(
        HospitalPatient,
        on_delete=models.CASCADE,
        related_name='access_requests'
    )

    requested_by = models.ForeignKey(
        HospitalStaff,
        on_delete=models.PROTECT,
        related_name='patient_access_requests'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    consent_method = models.CharField(
        max_length=10,
        choices=CONSENT_METHOD_CHOICES
    )
    guardian_name = models.CharField(
    max_length=150,
    blank=True,
    default=''
)

    guardian_relationship = models.CharField(
    max_length=50,
    blank=True,
    default=''
)

    requested_at = models.DateTimeField(auto_now_add=True)

    approved_at = models.DateTimeField(null=True, blank=True)

    expires_at = models.DateTimeField(null=True, blank=True)

def __str__(self):
        return f"{self.patient.patient_id} - {self.requested_by.employee_id}"

class PatientAccessAudit(models.Model):

    ACTION_CHOICES = [
        ('requested', 'Access Requested'),
        ('approved', 'Access Approved'),
        ('denied', 'Access Denied'),
        ('viewed', 'Records Viewed'),
        ('downloaded', 'Report Downloaded'),
        ('expired', 'Access Expired'),
        ('rejected', 'Access Attempt Rejected'),
    ]

    patient = models.ForeignKey(
        HospitalPatient,
        on_delete=models.PROTECT,
        related_name='access_audit_logs'
    )

    access_request = models.ForeignKey(
        PatientRecordAccess,
        on_delete=models.PROTECT,
        related_name='audit_logs',
        null=True,
        blank=True
    )

    performed_by = models.ForeignKey(
        HospitalStaff,
        on_delete=models.PROTECT,
        related_name='patient_access_audit_logs'
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES
    )

    details = models.TextField(blank=True)

    performed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient.patient_id} - {self.action}"

class PatientConsentOTP(models.Model):

    CHANNEL_CHOICES = [
        ('email', 'Email OTP'),
        ('mobile', 'Mobile OTP'),
    ]

    access_request = models.ForeignKey(
        PatientRecordAccess,
        on_delete=models.CASCADE,
        related_name='otp_challenges'
    )

    guardian = models.ForeignKey(
        PatientGuardian,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='consent_otp_challenges'
    )

    channel = models.CharField(
        max_length=10,
        choices=CHANNEL_CHOICES
    )
    recipient = models.CharField(
    max_length=254,
    blank=True,
    default=''
)

    otp_hash = models.CharField(max_length=128)

    attempts = models.PositiveSmallIntegerField(default=0)

    max_attempts = models.PositiveSmallIntegerField(default=5)

    expires_at = models.DateTimeField()

    is_used = models.BooleanField(default=False)

    verified_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"OTP for {self.access_request.patient.patient_id}"

class HospitalApplication(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    application_id = models.CharField(
        max_length=25,
        unique=True,
        editable=False
    )

    hospital_name = models.CharField(max_length=200)

    hospital_address = models.TextField()

    hospital_phone = models.CharField(
        max_length=10,
        validators=[mobile_number_validator]
    )

    hospital_email = models.EmailField()

    ceo_name = models.CharField(max_length=200)

    ceo_email = models.EmailField()

    ceo_phone = models.CharField(
        max_length=10,
        validators=[mobile_number_validator]
    )

    # ADD THIS NEW FIELD
    ceo = models.ForeignKey(
        'HospitalCEO',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='hospital_applications'
    )

    registration_document = models.FileField(
        upload_to='hospital_applications/'
    )


    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_hospital_applications'
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    rejection_reason = models.TextField(
        blank=True
    )

    created_hospital = models.OneToOneField(
        Hospital,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_application'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.application_id:
            self.application_id = (
                "MP-APP-" + uuid.uuid4().hex[:8].upper()
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.application_id} - {self.hospital_name}"
class PatientIdentity(models.Model):

    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]

    patient_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )

    full_name = models.CharField(max_length=150)

    date_of_birth = models.DateField()

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    phone_number = models.CharField(
        max_length=10,
        validators=[mobile_number_validator]
    )

    email = models.EmailField(blank=True)

    address = models.TextField()

    blood_group = models.CharField(
        max_length=10,
        default='Unknown'
    )

    emergency_contact_name = models.CharField(max_length=150)

    emergency_contact_phone = models.CharField(max_length=15)

    emergency_contact_relationship = models.CharField(max_length=50)

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.patient_id:
            self.patient_id = "MP-" + uuid.uuid4().hex[:12].upper()

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient_id} - {self.full_name}"
class ConsentPersonDetails(models.Model):

    CONSENT_TYPE_CHOICES = [
        ('patient', 'Patient'),
        ('guardian', 'Guardian'),
    ]

    access_request = models.OneToOneField(
        PatientRecordAccess,
        on_delete=models.PROTECT,
        related_name='consent_person_details'
    )

    consent_type = models.CharField(
        max_length=10,
        choices=CONSENT_TYPE_CHOICES
    )

    person_name = models.CharField(max_length=150)

    phone_number = models.CharField(max_length=15)

    relationship = models.CharField(
        max_length=50,
        blank=True,
        default=''
    )

    verified_at = models.DateTimeField()

    def __str__(self):
        return f"{self.person_name} - {self.consent_type}"
# ============================================================
# HOSPITAL CEO
# ============================================================

class HospitalCEO(models.Model):

    ceo_id = models.CharField(
        max_length=20,
        unique=True
    )

    ceo_name = models.CharField(
        max_length=200
    )

    designation = models.CharField(
        max_length=100
    )
    email = models.EmailField(
        blank=True,
        default=''
    )

    mobile_number = models.CharField(
        max_length=10,
        unique=True,
        validators=[mobile_number_validator]
    )

    mobile_verified = models.BooleanField(
        default=False
    )

    
    created_at = models.DateTimeField(
        auto_now_add=True
    )
    def save(self, *args, **kwargs):

        if not self.ceo_id:
            self.ceo_id = (
                "MP-CEO-" + uuid.uuid4().hex[:8].upper()
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ceo_name} - {self.ceo_id}"
# ============================================================
# HOSPITAL CEO OTP
# ============================================================

class HospitalCEOOTP(models.Model):

    ceo = models.ForeignKey(
        HospitalCEO,
        on_delete=models.CASCADE,
        related_name='otp_challenges'
    )

    otp_hash = models.CharField(max_length=128)

    attempts = models.PositiveSmallIntegerField(default=0)

    max_attempts = models.PositiveSmallIntegerField(default=5)

    expires_at = models.DateTimeField()

    is_used = models.BooleanField(default=False)

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"CEO OTP - {self.ceo.ceo_id}"