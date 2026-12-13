from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Assessment, Attempt, ConceptResult, Question

PW = "knowwise-demo-123"


class FlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)
        cls.assessment = Assessment.objects.get()

    def payload(self, mcq_correct=True, written="Normalization avoids storing the same information repeatedly."):
        data = {}
        for q in self.assessment.questions.all():
            if q.question_type == "mcq":
                data[f"q_{q.id}"] = q.options.get(is_correct=mcq_correct).id
            else:
                data[f"q_{q.id}"] = written
        return data

    def submit(self, **kw):
        self.client.login(username="student1", password=PW)
        return self.client.post(reverse("take_assessment", args=[self.assessment.pk]), self.payload(**kw))

    def test_full_learning_loop(self):
        resp = self.submit()
        attempt = Attempt.objects.get()
        self.assertRedirects(resp, reverse("attempt_result", args=[attempt.pk]))
        self.assertEqual(attempt.mcq_score, 1)
        self.assertIsNotNone(attempt.coverage)
        self.assertTrue(ConceptResult.objects.filter(status="demonstrated").exists())
        page = self.client.get(resp.url)
        self.assertContains(page, "Suggested next steps")

    def test_attempts_are_kept(self):
        self.submit()
        self.submit(written="An update anomaly means repeated data changed in many rows becomes inconsistent.")
        self.assertEqual(Attempt.objects.count(), 2)

    def test_student_cannot_open_teacher_pages(self):
        self.client.login(username="student1", password=PW)
        self.assertEqual(self.client.get(reverse("teacher_dashboard")).status_code, 403)

    def test_student_cannot_view_other_students_result(self):
        self.submit()
        attempt = Attempt.objects.get()
        self.client.logout()
        self.client.login(username="student2", password=PW)
        self.assertEqual(self.client.get(reverse("attempt_result", args=[attempt.pk])).status_code, 403)

    def test_teacher_can_view_and_dashboard_works(self):
        self.submit()
        attempt = Attempt.objects.get()
        self.client.logout()
        self.client.login(username="teacher1", password=PW)
        self.assertEqual(self.client.get(reverse("attempt_result", args=[attempt.pk])).status_code, 200)
        self.assertContains(self.client.get(reverse("teacher_dashboard")), "Most common gaps")
        self.assertEqual(self.client.get(reverse("teacher_student", args=[attempt.student_id])).status_code, 200)

    def test_anonymous_redirected_and_long_answer_rejected(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("student_dashboard")).status_code, 302)
        resp = self.submit(written="x" * 2500)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Attempt.objects.count(), 0)

    def test_public_registration_creates_student_only(self):
        self.client.post(reverse("register"), {
            "username": "newbie", "email": "n@example.com",
            "password1": "S0me-long-pass-77", "password2": "S0me-long-pass-77", "role": "teacher"})
        from django.contrib.auth import get_user_model
        self.assertEqual(get_user_model().objects.get(username="newbie").role, "student")
