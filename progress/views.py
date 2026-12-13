from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.http import Http404

from accounts.decorators import role_required
from assessments.models import Assessment, Attempt, ConceptResult
from recommendations.services import student_recommendations

User = get_user_model()


def home(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return redirect("teacher_dashboard" if request.user.is_teacher else "student_dashboard")


@role_required("student")
def student_dashboard(request):
    attempts = list(
        Attempt.objects.filter(student=request.user).select_related("assessment__topic")
    )
    by_assessment = {}
    for a in attempts:  # newest first
        by_assessment.setdefault(a.assessment_id, []).append(a)
    available = []
    for assessment in Assessment.objects.select_related("topic__subject").order_by("topic__name", "title"):
        history = by_assessment.get(assessment.id, [])
        available.append(
            {
                "assessment": assessment,
                "latest": history[0] if history else None,
                "count": len(history),
                "trend": [h.coverage for h in reversed(history) if h.coverage is not None],
            }
        )
    scored = [a.coverage for a in attempts if a.coverage is not None]
    return render(
        request,
        "progress/student_dashboard.html",
        {
            "available": available,
            "recent": attempts[:5],
            "recommendations": student_recommendations(request.user),
            "latest_coverage": scored[0] if scored else None,
        },
    )


@role_required("teacher")
def teacher_dashboard(request):
    teacher = request.user
    attempts = Attempt.objects.filter(assessment__topic__subject__teacher=teacher)
    gap_rows = (
        ConceptResult.objects.filter(answer__attempt__assessment__topic__subject__teacher=teacher)
        .values("concept__name", "concept__topic__name")
        .annotate(total=Count("id"), weak=Count("id", filter=~Q(status="demonstrated")))
    )
    gaps = sorted(
        (
            {"name": r["concept__name"], "topic": r["concept__topic__name"],
             "pct": round(r["weak"] / r["total"] * 100) if r["total"] else 0, "total": r["total"]}
            for r in gap_rows
        ),
        key=lambda g: -g["pct"],
    )[:8]
    latest = {}
    for a in attempts.select_related("student", "assessment"):
        latest.setdefault(a.student_id, a)
    students = sorted(latest.values(), key=lambda a: (a.coverage if a.coverage is not None else 101))
    total_students = User.objects.filter(role="student").count()
    return render(
        request,
        "progress/teacher_dashboard.html",
        {
            "subjects": teacher.subjects.all(),
            "gaps": gaps,
            "students": students,
            "participants": len(latest),
            "total_students": total_students,
            "attempt_count": attempts.count(),
        },
    )


@role_required("teacher")
def teacher_student(request, pk):
    student = get_object_or_404(User, pk=pk, role="student")
    attempts = Attempt.objects.filter(
        student=student, assessment__topic__subject__teacher=request.user
    ).select_related("assessment")
    if not attempts.exists():
        raise Http404
    return render(request, "progress/teacher_student.html", {"student": student, "attempts": attempts})
