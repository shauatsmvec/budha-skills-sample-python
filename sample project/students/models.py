from django.db import models, transaction
from django.utils import timezone


class Student(models.Model):
    """Represents a college student stored in PostgreSQL."""

    DEPARTMENT_CHOICES = [
        ("CS", "Computer Science"),
        ("IT", "Information Technology"),
        ("ECE", "Electronics & Communication"),
        ("EEE", "Electrical Engineering"),
        ("ME", "Mechanical Engineering"),
        ("CE", "Civil Engineering"),
        ("BBA", "Business Administration"),
    ]

    YEAR_CHOICES = [
        (1, "1st Year"),
        (2, "2nd Year"),
        (3, "3rd Year"),
        (4, "4th Year"),
    ]

    GENDER_CHOICES = [
        ("Female", "Female"),
        ("Male", "Male"),
        ("Non-Binary", "Non-Binary"),
        ("Prefer not to say", "Prefer not to say"),
    ]

    STATUS_ACTIVE = "Active"
    STATUS_INACTIVE = "Inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    student_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        help_text="Automatically generated identifier (for example, STU-2026-001).",
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES)
    year_of_study = models.PositiveSmallIntegerField(choices=YEAR_CHOICES)
    gender = models.CharField(
        max_length=25,
        choices=GENDER_CHOICES,
        blank=True,
        default="",
    )
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True, default="")
    enrollment_date = models.DateField(default=timezone.localdate)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.student_id} - {self.full_name}"

    @classmethod
    def generate_student_id(cls):
        """Generate the next sequential student ID for the current year."""
        year = timezone.localdate().year
        prefix = f"STU-{year}-"
        last_student = (
            cls.objects.filter(student_id__startswith=prefix)
            .order_by("-student_id")
            .first()
        )
        next_number = 1
        if last_student:
            try:
                next_number = int(last_student.student_id.split("-")[-1]) + 1
            except (ValueError, IndexError):
                next_number = cls.objects.count() + 1
        return f"{prefix}{next_number:03d}"

    def save(self, *args, **kwargs):
        if not self.student_id:
            with transaction.atomic():
                self.student_id = self.generate_student_id()
                super().save(*args, **kwargs)
            return
        super().save(*args, **kwargs)
