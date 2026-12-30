
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

from .models import Hospital, Department, HospitalStaff
from .models import HospitalPatient
from .models import MedicalRecord, PatientVisit
from django.core.validators import RegexValidator
from datetime import date

indian_mobile_validator = RegexValidator(
    regex=r'^[6-9][0-9]{9}$',
    message="Enter a valid 10-digit Indian mobile number."
)
from django.core.validators import RegexValidator

dob_validator = RegexValidator(
    regex=r'^(0[1-9]|[12][0-9]|3[01])/(0[1-9]|1[0-2])/[0-9]{4}$',
    message="Enter DOB in DD/MM/YYYY format."
)


class HospitalStaffRegistrationForm(UserCreationForm):

    full_name = forms.CharField(max_length=150)

    hospital = forms.ModelChoiceField(
        queryset=Hospital.objects.all()
    )

    employee_id = forms.CharField(max_length=50)

    role = forms.ChoiceField(
        choices=HospitalStaff.ROLE_CHOICES
    )
    phone_number = forms.CharField(
    max_length=10,
    validators=[indian_mobile_validator],
    widget=forms.TextInput(attrs={
        'maxlength': '10',
        'minlength': '10',
        'pattern': '[6-9][0-9]{9}',
        'inputmode': 'numeric',
        'placeholder': 'Enter 10-digit mobile number'
    }),
    error_messages={
        'required': 'Mobile number is required.'
    }
)

    designation = forms.CharField(max_length=100)

    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False
    )

    blood_group = forms.ChoiceField(
        choices=HospitalStaff.BLOOD_GROUP_CHOICES,
        required=False,
        label="Blood Group"
    )

    class Meta:
        model = User
        fields = [
            'username',
            'full_name',
            'password1',
            'password2',
        ]
    def save(self, commit=True):
        user = super().save(commit=False)

        full_name = self.cleaned_data['full_name']
        user.first_name = full_name

        if commit:
            user.save()

        return user
class HospitalStaffLoginForm(forms.Form):

    hospital_identifier = forms.CharField(
        max_length=200,
        label="Hospital ID or Hospital Email",
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter Hospital ID or registered email'
        })
    )

    username = forms.CharField(
        max_length=150,
        label="Staff Username",
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your username'
        })
    )

    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter your password'
        })
    )

from django.core.validators import RegexValidator

indian_mobile_validator = RegexValidator(
    regex=r'^[6-9][0-9]{9}$',
    message="Enter a valid 10-digit Indian mobile number."
)


class HospitalPatientForm(forms.ModelForm):

    date_of_birth = forms.DateField(
        input_formats=['%d/%m/%Y'],
        widget=forms.TextInput(attrs={
            'type': 'text',
            'placeholder': 'DD/MM/YYYY',
            'maxlength': '10',
            'minlength': '10',
            'pattern': r'\d{2}/\d{2}/\d{4}',
            'inputmode': 'numeric',
        })
    )

    class Meta:
        model = HospitalPatient

        fields = [
            'full_name',
            'date_of_birth',
            'gender',
            'phone_number',
            'email',
            'address',
            'blood_group',
            'emergency_contact_name',
            'emergency_contact_phone',
            'emergency_contact_relationship',
        ]

        widgets = {
            'address': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')

        if dob and dob > date.today():
            raise forms.ValidationError(
                "Date of birth cannot be in the future."
            )

        return dob

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = False

        for field_name in ['phone_number', 'emergency_contact_phone']:
            if field_name in self.fields:
                self.fields[field_name].validators.append(
                    indian_mobile_validator
                )

                self.fields[field_name].widget.attrs.update({
                    'maxlength': '10',
                    'minlength': '10',
                    'pattern': '[6-9][0-9]{9}',
                    'inputmode': 'numeric',
                })

from .models import MedicalRecord



class MedicalRecordUploadForm(forms.ModelForm):

    existing_visit = forms.ModelChoiceField(
        queryset=PatientVisit.objects.none(),
        required=False,
        label="Attach to Existing Visit",
        empty_label="Create a New Visit"
    )

    visit_type = forms.ChoiceField(
        choices=[('', 'Select Visit Type')] + PatientVisit.VISIT_TYPE_CHOICES,
        required=False,
        label="Visit Type"
    )

    diagnosis = forms.CharField(
    required=False,
    widget=forms.Textarea(attrs={
        'rows': 3,
        'placeholder': 'Enter the reason for the patient visit.'
    }),
    label="Diagnosis"
)

    treatment_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
        label="Treatment Notes"
    )

    class Meta:
        model = MedicalRecord

        fields = [
            'patient',
            'title',
            'description',
            'report_file',
        ]

        widgets = {
            'description': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

    def clean(self):
     cleaned_data = super().clean()

     existing_visit = cleaned_data.get('existing_visit')
     visit_type = cleaned_data.get('visit_type')
     diagnosis = cleaned_data.get('diagnosis')

     if not existing_visit:

        if not visit_type:
            self.add_error(
                'visit_type',
                'Select a visit type when creating a new visit.'
            )

        if not diagnosis or not diagnosis.strip():
            self.add_error(
                'diagnosis',
                'Please enter the cause of the patient visit.'
            )

     return cleaned_data

from .models import Hospital


class HospitalRegistrationForm(forms.ModelForm):

    password = forms.CharField(
        label="Create Hospital Password",
        widget=forms.PasswordInput,
        min_length=8
    )

    confirm_password = forms.CharField(
        label="Confirm Hospital Password",
        widget=forms.PasswordInput
    )

    class Meta:
        model = Hospital
        fields = [
            'hospital_name',
            'hospital_address',
            'phone_number',
            'email',
        ]

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if Hospital.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This hospital email is already registered."
            )

        return email

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error(
                'confirm_password',
                "Passwords do not match."
            )

        return cleaned_data

    def save(self, commit=True):
        hospital = super().save(commit=False)

        hospital.set_hospital_password(
            self.cleaned_data['password']
        )

        if commit:
            hospital.save()

        return hospital
from .models import HospitalApplication

class HospitalApplicationForm(forms.ModelForm):

    class Meta:
        model = HospitalApplication

        fields = [
            'hospital_name',
            'hospital_address',
            'hospital_phone',
            'hospital_email',
            'ceo_name',
            'ceo_email',
            'ceo_phone',
            'registration_document',
        ]

        widgets = {
            'hospital_address': forms.Textarea(
                attrs={'rows': 3}
            ),
            'registration_document': forms.FileInput(),
        }

    def clean_hospital_email(self):
        email = self.cleaned_data['hospital_email'].strip().lower()

        if Hospital.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This hospital is already registered."
            )

        if HospitalApplication.objects.filter(
            hospital_email__iexact=email,
            status='pending'
        ).exists():
            raise forms.ValidationError(
                "An application for this hospital email is already pending."
            )

        return email

    def clean_hospital_phone(self):
        phone = self.cleaned_data['hospital_phone']

        existing_hospital = Hospital.objects.filter(
            phone_number=phone
        ).exists()

        pending_application = HospitalApplication.objects.filter(
            hospital_phone=phone,
            status='pending'
        ).exists()

        if existing_hospital or pending_application:
            self.duplicate_phone = True
        else:
            self.duplicate_phone = False

        return phone