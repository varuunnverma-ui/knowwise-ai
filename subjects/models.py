from django.conf import settings
from django.db import models


class Subject(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="subjects",
        limit_choices_to={"role": "teacher"},
    )

    def __str__(self):
        return self.name


class Topic(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="topics")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.subject.name} / {self.name}"


class Concept(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="concepts")
    name = models.CharField(max_length=120)
    explanation = models.TextField(help_text="Teacher-written reference explanation.")
    keywords = models.TextField(
        blank=True,
        help_text="Important terms, synonyms and example phrases, one per line.",
    )

    def keyword_list(self):
        return [k.strip() for k in self.keywords.splitlines() if k.strip()]

    def __str__(self):
        return self.name


class MisconceptionRule(models.Model):
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE, related_name="rules")
    pattern = models.CharField(max_length=200, help_text="Incorrect phrase to look for.")
    correction = models.TextField(help_text="Corrective explanation shown to the student.")

    def __str__(self):
        return f"{self.concept.name}: {self.pattern}"


class LearningResource(models.Model):
    class Kind(models.TextChoices):
        NOTE = "note", "Short explanation"
        EXAMPLE = "example", "Worked example"
        VIDEO = "video", "Video"
        PRACTICE = "practice", "Practice question"

    concept = models.ForeignKey(Concept, on_delete=models.CASCADE, related_name="resources")
    title = models.CharField(max_length=160)
    resource_type = models.CharField(max_length=10, choices=Kind.choices, default=Kind.NOTE)
    url = models.URLField(blank=True)
    content = models.TextField(blank=True)

    def __str__(self):
        return self.title
