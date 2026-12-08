from django.contrib import admin
from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_id",
        "full_name",
        "email",
        "department",
        "year_of_study",
        "status",
        "enrollment_date",
    )
    list_filter = ("department", "year_of_study", "status")
    search_fields = ("student_id", "full_name", "email", "phone")
    readonly_fields = ("student_id", "created_at", "updated_at")
