
from django.contrib import admin
from django.utils import timezone

from .models import (
    Hospital,
    Department,
    HospitalStaff,
    HospitalAdministrator,
    HospitalApplication,
)


class HospitalReadOnlyAdmin(admin.ModelAdmin):

    def get_hospital(self, request):
        username = request.user.username

        if not username.startswith("hospital_"):
            return None

        hospital_id = username.replace("hospital_", "", 1)

        return Hospital.objects.filter(
            hospital_id=hospital_id
        ).first()

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        hospital = self.get_hospital(request)

        if hospital is None:
            return queryset.none()

        if self.model == Hospital:
            return queryset.filter(pk=hospital.pk)

        return queryset.filter(hospital=hospital)

    def has_module_permission(self, request):
        return (
            request.user.is_authenticated
            and request.user.is_active
            and request.user.is_staff
            and self.get_hospital(request) is not None
        )

    def has_view_permission(self, request, obj=None):
        hospital = self.get_hospital(request)

        if hospital is None:
            return False

        if obj is not None:
            if self.model == Hospital:
                return obj.pk == hospital.pk

            return obj.hospital_id == hospital.pk

        return True

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class HospitalApplicationAdmin(admin.ModelAdmin):

    list_display = (
        'application_id',
        'hospital_name',
        'hospital_email',
        'ceo_name',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        'application_id',
        'hospital_name',
        'hospital_email',
        'ceo_name',
        'ceo_email',
    )

    readonly_fields = (
        'application_id',
        'ceo',
        'hospital_name',
        'hospital_address',
        'hospital_phone',
        'hospital_email',
        'ceo_name',
        'ceo_email',
        'ceo_phone',
        'registration_document',
        'reviewed_by',
        'reviewed_at',
        'created_hospital',
        'created_at',
    )

    fields = (
        'application_id',
        'hospital_name',
        'hospital_address',
        'hospital_phone',
        'hospital_email',
        'ceo',
        'ceo_name',
        'ceo_email',
        'ceo_phone',
        'registration_document',
        'status',
        'rejection_reason',
        'reviewed_by',
        'reviewed_at',
        'created_hospital',
        'created_at',
    )

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):

        if obj.status in ('approved', 'rejected'):
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()

        super().save_model(request, obj, form, change)


admin.site.register(Hospital, HospitalReadOnlyAdmin)
admin.site.register(Department, HospitalReadOnlyAdmin)
admin.site.register(HospitalStaff, HospitalReadOnlyAdmin)
admin.site.register(HospitalAdministrator, HospitalReadOnlyAdmin)

admin.site.register(
    HospitalApplication,
    HospitalApplicationAdmin
)
