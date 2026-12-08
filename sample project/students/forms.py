import re
from django import forms
from django.utils import timezone
from .models import Student


class StudentForm(forms.ModelForm):
    """ModelForm for creating and editing Student records with validation."""

    class Meta:
        model = Student
        fields = [
            "full_name",
            "email",
            "phone",
            "department",
            "year_of_study",
            "gender",
            "date_of_birth",
            "address",
            "enrollment_date",
            "status",
        ]
        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g., Asha Sharma",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g., asha.sharma@college.edu",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g., +91 9876543210",
                }
            ),
            "department": forms.Select(attrs={"class": "form-select"}),
            "year_of_study": forms.Select(attrs={"class": "form-select"}),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "date_of_birth": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Optional street, city, and postal code",
                }
            ),
            "enrollment_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["gender"].required = False
        self.fields["gender"].choices = [("", "Select gender (optional)")] + list(
            Student.GENDER_CHOICES
        )

    def clean_full_name(self):
        name = self.cleaned_data.get("full_name", "").strip()
        if len(name) < 2:
            raise forms.ValidationError(
                "Full name must be at least 2 characters long."
            )
        return name

    def clean_email(self):
        return self.cleaned_data.get("email", "").strip().lower()

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        digits = re.sub(r"\D", "", phone)
        if not re.fullmatch(r"[+\d\s\-()]+", phone) or not (7 <= len(digits) <= 15):
            raise forms.ValidationError(
                "Enter a valid phone number containing 7 to 15 digits."
            )
        return phone

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")
        if dob and dob > timezone.localdate():
            raise forms.ValidationError("Date of birth cannot be in the future.")
        return dob
