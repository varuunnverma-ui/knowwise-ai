from django.conf import settings
from django.db import models

from nlp_engine.engine import STATUS_CHOICES
from subjects.models import Concept, Topic


class Assessment(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="assessments")
    title = models.CharField(max_length=160)
    instructions = models.TextField(blank=True)

    def __str__(self):
        return self.title


class Question(models.Model):
    class Type(models.TextChoices):
        MCQ = "mcq", "Multiple choice"
        WRITTEN = "written", "Written explanation"

    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    question_type = models.CharField(max_length=10, choices=Type.choices, default=Type.WRITTEN)
    marks = models.PositiveSmallIntegerField(default=1)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.text[:60]


class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class QuestionConcept(models.Model):
    """Expected concepts for a question and how important each one is."""

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="concept_links")
    concept = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name="question_links")
    weight = models.FloatField(default=1.0)

    class Meta:
        unique_together = ("question", "concept")


class Attempt(models.Model):
    """Every attempt is stored; earlier results are never overwritten."""

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name="attempts")
    submitted_at = models.DateTimeField(auto_now_add=True)
    mcq_score = models.FloatField(default=0)
    mcq_total = models.FloatField(default=0)
    coverage = models.FloatField(null=True, blank=True)  # written concept coverage, 0-100

    class Meta:
        ordering = ["-submitted_at", "-id"]


class Answer(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.PROTECT, related_name="answers")
    response = models.TextField(blank=True)  # original text, kept apart from analysis
    selected_option = models.ForeignKey(Option, null=True, blank=True, on_delete=models.SET_NULL)
    score = models.FloatField(default=0)
    analysis_version = models.CharField(max_length=40, blank=True)


class ConceptResult(models.Model):
    CSS = {"demonstrated": "ok", "partial": "part", "not_demonstrated": "none", "misconception": "mis"}

    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, related_name="results")
    concept = models.ForeignKey(Concept, on_delete=models.PROTECT, related_name="results")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    similarity_score = models.FloatField(default=0)
    score = models.FloatField(default=0)
    weight = models.FloatField(default=1.0)
    feedback = models.TextField(blank=True)

    @property
    def css_class(self):
        return self.CSS.get(self.status, "none")
