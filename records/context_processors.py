from .models import Hospital, HospitalAdministrator


def hospital_dashboard(request):

    hospital = None
    administrator = None
    staff_count = 0
    department_count = 0

    if request.user.is_authenticated:

        username = request.user.username

        if username.startswith("hospital_"):

            hospital_id = username.replace("hospital_", "", 1)

            hospital = Hospital.objects.filter(
                hospital_id=hospital_id
            ).first()

            if hospital:
                administrator = HospitalAdministrator.objects.filter(
                    hospital=hospital
                ).select_related('user').first()

                staff_count = hospital.staff_members.count()
                department_count = hospital.departments.count()

    return {
        'current_hospital': hospital,
        'hospital_administrator': administrator,
        'hospital_staff_count': staff_count,
        'hospital_department_count': department_count,
    }