from datetime import date, timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import StudentForm
from .models import Student
from .views import DASHBOARD_STATS_CACHE_KEY, STUDENT_LIST_CACHE_KEY


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
)
class StudentModelTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_student_id_auto_generation_and_sequence(self):
        year = timezone.localdate().year
        first = Student.objects.create(
            full_name="Asha Sharma",
            email="asha@example.com",
            phone="+91 9876543210",
            department="CS",
            year_of_study=2,
        )
        second = Student.objects.create(
            full_name="Ravi Verma",
            email="ravi@example.com",
            phone="+91 9876543211",
            department="IT",
            year_of_study=3,
        )

        self.assertEqual(first.student_id, f"STU-{year}-001")
        self.assertEqual(second.student_id, f"STU-{year}-002")
        self.assertEqual(str(first), f"STU-{year}-001 - Asha Sharma")

    def test_student_id_does_not_collide_after_deletion(self):
        year = timezone.localdate().year
        first = Student.objects.create(
            full_name="First Student",
            email="first@example.com",
            phone="9876543210",
            department="CS",
            year_of_study=1,
        )
        Student.objects.create(
            full_name="Second Student",
            email="second@example.com",
            phone="9876543211",
            department="CS",
            year_of_study=1,
        )
        first.delete()

        third = Student.objects.create(
            full_name="Third Student",
            email="third@example.com",
            phone="9876543212",
            department="CS",
            year_of_study=1,
        )
        self.assertEqual(third.student_id, f"STU-{year}-003")


class StudentFormTests(TestCase):
    def test_valid_student_form(self):
        form = StudentForm(
            data={
                "full_name": "Meena Nair",
                "email": "MEENA@EXAMPLE.COM",
                "phone": "+91 9123456789",
                "department": "ECE",
                "year_of_study": 2,
                "gender": "",
                "date_of_birth": "2005-05-10",
                "address": "123 Campus Road",
                "enrollment_date": date.today().isoformat(),
                "status": Student.STATUS_ACTIVE,
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["email"], "meena@example.com")

    def test_rejects_short_name_invalid_phone_and_future_dob(self):
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        form = StudentForm(
            data={
                "full_name": "A",
                "email": "invalid@example.com",
                "phone": "123",
                "department": "CS",
                "year_of_study": 1,
                "date_of_birth": tomorrow,
                "enrollment_date": date.today().isoformat(),
                "status": Student.STATUS_ACTIVE,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("full_name", form.errors)
        self.assertIn("phone", form.errors)
        self.assertIn("date_of_birth", form.errors)


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
)
class StudentViewsAndCacheTests(TestCase):
    def setUp(self):
        cache.clear()
        self.active_student = Student.objects.create(
            full_name="Asha Sharma",
            email="asha@college.edu",
            phone="9876543210",
            department="CS",
            year_of_study=2,
            status=Student.STATUS_ACTIVE,
        )
        self.inactive_student = Student.objects.create(
            full_name="Imran Khan",
            email="imran@college.edu",
            phone="9876543211",
            department="ME",
            year_of_study=4,
            status=Student.STATUS_INACTIVE,
        )

    def test_dashboard_stats_and_cache(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_students"], 2)
        self.assertEqual(response.context["active_students"], 1)
        self.assertEqual(response.context["inactive_students"], 1)
        self.assertFalse(response.context["cache_hit"])
        self.assertIsNotNone(cache.get(DASHBOARD_STATS_CACHE_KEY))

        second_response = self.client.get(reverse("dashboard"))
        self.assertTrue(second_response.context["cache_hit"])

    def test_student_list_caching_and_invalidation_on_crud(self):
        # First load populates cache (MISS -> cached)
        list_resp = self.client.get(reverse("student_list"))
        self.assertEqual(list_resp.status_code, 200)
        self.assertFalse(list_resp.context["cache_hit"])
        self.assertEqual(len(cache.get(STUDENT_LIST_CACHE_KEY)), 2)

        # Second load hits cache
        cached_resp = self.client.get(reverse("student_list"))
        self.assertTrue(cached_resp.context["cache_hit"])

        # Create student invalidates cache
        create_resp = self.client.post(
            reverse("student_create"),
            data={
                "full_name": "Priya Patel",
                "email": "priya@college.edu",
                "phone": "9876500000",
                "department": "IT",
                "year_of_study": 1,
                "enrollment_date": date.today().isoformat(),
                "status": Student.STATUS_ACTIVE,
            },
        )
        self.assertEqual(create_resp.status_code, 302)
        self.assertIsNone(cache.get(STUDENT_LIST_CACHE_KEY))
        self.assertIsNone(cache.get(DASHBOARD_STATS_CACHE_KEY))

        created = Student.objects.get(email="priya@college.edu")

        # Re-warm cache then update student -> invalidates cache
        self.client.get(reverse("student_list"))
        self.assertEqual(len(cache.get(STUDENT_LIST_CACHE_KEY)), 3)

        update_resp = self.client.post(
            reverse("student_update", args=[created.pk]),
            data={
                "full_name": "Priya Patel Updated",
                "email": "priya@college.edu",
                "phone": "9876500001",
                "department": "CS",
                "year_of_study": 2,
                "enrollment_date": date.today().isoformat(),
                "status": Student.STATUS_INACTIVE,
            },
        )
        self.assertEqual(update_resp.status_code, 302)
        self.assertIsNone(cache.get(STUDENT_LIST_CACHE_KEY))

        # Re-warm cache then delete student -> invalidates cache
        self.client.get(reverse("student_list"))
        self.assertIsNotNone(cache.get(STUDENT_LIST_CACHE_KEY))

        del_get = self.client.get(reverse("student_delete", args=[created.pk]))
        self.assertEqual(del_get.status_code, 200)

        del_post = self.client.post(reverse("student_delete", args=[created.pk]))
        self.assertEqual(del_post.status_code, 302)
        self.assertIsNone(cache.get(STUDENT_LIST_CACHE_KEY))
        self.assertFalse(Student.objects.filter(pk=created.pk).exists())

    def test_search_filter_and_pagination(self):
        # Add 8 more students -> total 10 -> 2 pages (8 on page 1, 2 on page 2)
        for i in range(8):
            Student.objects.create(
                full_name=f"Student {i:02d}",
                email=f"student{i}@college.edu",
                phone=f"98000000{i:02d}",
                department="CS" if i % 2 == 0 else "ECE",
                year_of_study=(i % 4) + 1,
                status=Student.STATUS_ACTIVE,
            )

        page1 = self.client.get(reverse("student_list"))
        self.assertEqual(len(page1.context["page_obj"]), 8)
        self.assertTrue(page1.context["page_obj"].has_next())

        page2 = self.client.get(reverse("student_list") + "?page=2")
        self.assertEqual(len(page2.context["page_obj"]), 2)
        self.assertTrue(page2.context["page_obj"].has_previous())

        # Search by name
        search_name = self.client.get(reverse("student_list") + "?q=Asha")
        self.assertEqual(search_name.context["total_filtered"], 1)
        self.assertContains(search_name, "Asha Sharma")

        # Search by student_id
        search_id = self.client.get(
            reverse("student_list") + f"?q={self.inactive_student.student_id}"
        )
        self.assertEqual(search_id.context["total_filtered"], 1)
        self.assertContains(search_id, "Imran Khan")

        # Filter by department and status
        filter_dept = self.client.get(reverse("student_list") + "?department=ME&status=Inactive")
        self.assertEqual(filter_dept.context["total_filtered"], 1)
        self.assertContains(filter_dept, "Imran Khan")
