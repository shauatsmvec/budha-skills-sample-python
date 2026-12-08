from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import StudentForm
from .models import Student

STUDENT_LIST_CACHE_KEY = "student_list"
DASHBOARD_STATS_CACHE_KEY = "dashboard_stats"
STUDENTS_PER_PAGE = 8


def _cache_timeout():
    return getattr(settings, "CACHE_TTL", 300)


def invalidate_student_cache():
    """Remove cached student list and dashboard stats after any write operation."""
    cache.delete(STUDENT_LIST_CACHE_KEY)
    cache.delete(DASHBOARD_STATS_CACHE_KEY)


def get_cached_student_list():
    """
    Retrieve the ordered student list from Redis when available.
    On a cache miss, query PostgreSQL and store the result in Redis.
    """
    students = cache.get(STUDENT_LIST_CACHE_KEY)
    if students is not None:
        return students, True

    queryset = Student.objects.all().order_by("-created_at", "-id")
    students = [
        {
            "id": student.id,
            "student_id": student.student_id,
            "full_name": student.full_name,
            "email": student.email,
            "phone": student.phone,
            "department": student.department,
            "department_display": student.get_department_display(),
            "year_of_study": student.year_of_study,
            "year_display": student.get_year_of_study_display(),
            "status": student.status,
            "enrollment_date": student.enrollment_date,
            "created_at": student.created_at,
        }
        for student in queryset
    ]
    cache.set(STUDENT_LIST_CACHE_KEY, students, timeout=_cache_timeout())
    return students, False


def dashboard(request):
    """Display summary metrics and recently registered students."""
    stats = cache.get(DASHBOARD_STATS_CACHE_KEY)
    cache_hit = stats is not None

    if stats is None:
        all_students = Student.objects.all().order_by("-created_at", "-id")
        total_students = all_students.count()
        active_students = all_students.filter(status=Student.STATUS_ACTIVE).count()
        inactive_students = all_students.filter(
            status=Student.STATUS_INACTIVE
        ).count()
        recent_students = [
            {
                "id": student.id,
                "student_id": student.student_id,
                "full_name": student.full_name,
                "email": student.email,
                "department_display": student.get_department_display(),
                "year_display": student.get_year_of_study_display(),
                "status": student.status,
                "enrollment_date": student.enrollment_date,
            }
            for student in all_students[:5]
        ]
        stats = {
            "total_students": total_students,
            "active_students": active_students,
            "inactive_students": inactive_students,
            "recent_students": recent_students,
        }
        cache.set(DASHBOARD_STATS_CACHE_KEY, stats, timeout=_cache_timeout())

    context = {
        **stats,
        "cache_hit": cache_hit,
        "active_nav": "dashboard",
    }
    return render(request, "students/dashboard.html", context)


def student_list(request):
    """List students with Redis caching, search, department/status filters, and pagination."""
    all_students, cache_hit = get_cached_student_list()

    search_query = request.GET.get("q", "").strip()
    department_filter = request.GET.get("department", "").strip()
    status_filter = request.GET.get("status", "").strip()

    filtered_students = all_students
    if search_query:
        query_lower = search_query.lower()
        filtered_students = [
            student
            for student in filtered_students
            if query_lower in student["full_name"].lower()
            or query_lower in student["student_id"].lower()
        ]
    if department_filter:
        filtered_students = [
            student
            for student in filtered_students
            if student["department"] == department_filter
        ]
    if status_filter:
        filtered_students = [
            student
            for student in filtered_students
            if student["status"] == status_filter
        ]

    paginator = Paginator(filtered_students, STUDENTS_PER_PAGE)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "students": page_obj,
        "total_filtered": len(filtered_students),
        "search_query": search_query,
        "department_filter": department_filter,
        "status_filter": status_filter,
        "department_choices": Student.DEPARTMENT_CHOICES,
        "status_choices": Student.STATUS_CHOICES,
        "cache_hit": cache_hit,
        "active_nav": "students",
    }
    return render(request, "students/student_list.html", context)


def student_detail(request, pk):
    """Display full details for a single student."""
    student = get_object_or_404(Student, pk=pk)
    return render(
        request,
        "students/student_detail.html",
        {"student": student, "active_nav": "students"},
    )


def student_create(request):
    """Create a new student record and invalidate the Redis cache."""
    if request.method == "POST":
        form = StudentForm(request.POST)
        if form.is_valid():
            student = form.save()
            invalidate_student_cache()
            messages.success(
                request,
                f"Student {student.full_name} ({student.student_id}) was added successfully.",
            )
            return redirect("student_detail", pk=student.pk)
        messages.error(request, "Please correct the highlighted errors below.")
    else:
        form = StudentForm()

    return render(
        request,
        "students/student_form.html",
        {
            "form": form,
            "is_edit": False,
            "active_nav": "add_student",
        },
    )


def student_update(request, pk):
    """Update an existing student record and invalidate the Redis cache."""
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            updated_student = form.save()
            invalidate_student_cache()
            messages.success(
                request,
                f"Student {updated_student.full_name} ({updated_student.student_id}) was updated.",
            )
            return redirect("student_detail", pk=updated_student.pk)
        messages.error(request, "Please correct the highlighted errors below.")
    else:
        form = StudentForm(instance=student)

    return render(
        request,
        "students/student_form.html",
        {
            "form": form,
            "student": student,
            "is_edit": True,
            "active_nav": "students",
        },
    )


def student_delete(request, pk):
    """Confirm and delete a student record, then invalidate the Redis cache."""
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        label = f"{student.full_name} ({student.student_id})"
        student.delete()
        invalidate_student_cache()
        messages.success(request, f"Student {label} was deleted.")
        return redirect("student_list")

    return render(
        request,
        "students/student_confirm_delete.html",
        {"student": student, "active_nav": "students"},
    )


def health_check(request):
    """Lightweight health endpoint verifying PostgreSQL and Redis connectivity."""
    db_status = "ok"
    redis_status = "ok"
    http_status = 200

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.fetchone()
    except Exception as exc:
        db_status = f"error: {exc}"
        http_status = 503

    try:
        cache.set("health_check_ping", "pong", timeout=10)
        if cache.get("health_check_ping") != "pong":
            redis_status = "error: unexpected cache value"
            http_status = 503
    except Exception as exc:
        redis_status = f"error: {exc}"
        http_status = 503

    return JsonResponse(
        {
            "status": "ok" if http_status == 200 else "degraded",
            "database": db_status,
            "redis": redis_status,
        },
        status=http_status,
    )
