from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from recommendations.services import recommendations_for_results

from .models import Assessment, Attempt, ConceptResult
from .services import submit_attempt, validate_submission


@role_required("student")
def take(request, pk):
    assessment = get_object_or_404(
        Assessment.objects.select_related("topic__subject").prefetch_related("questions__options"), pk=pk
    )
    questions = list(assessment.questions.all())
    for q in questions:
        q.posted = request.POST.get(f"q_{q.id}", "")
    errors = []
    if request.method == "POST":
        errors = validate_submission(assessment, request.POST)
        if not errors:
            attempt = submit_attempt(request.user, assessment, request.POST)
            return redirect("attempt_result", pk=attempt.pk)
    return render(
        request,
        "assessments/take.html",
        {"assessment": assessment, "questions": questions, "errors": errors},
    )


@login_required
def result(request, pk):
    attempt = get_object_or_404(
        Attempt.objects.select_related("assessment__topic__subject", "student"), pk=pk
    )
    is_owner = attempt.student_id == request.user.id
    is_teacher = attempt.assessment.topic.subject.teacher_id == request.user.id
    if not (is_owner or is_teacher):
        raise PermissionDenied
    answers = list(
        attempt.answers.select_related("question", "selected_option").prefetch_related("results__concept")
    )
    results = [r for a in answers for r in a.results.all()]
    previous = (
        Attempt.objects.filter(student=attempt.student, assessment=attempt.assessment, id__lt=attempt.id)
        .order_by("-id").first()
    )
    delta = None
    if previous and previous.coverage is not None and attempt.coverage is not None:
        delta = round(attempt.coverage - previous.coverage, 1)
    return render(
        request,
        "assessments/result.html",
        {
            "attempt": attempt,
            "answers": answers,
            "recommendations": recommendations_for_results(results),
            "delta": delta,
        },
    )
