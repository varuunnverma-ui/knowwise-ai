from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand

from assessments.models import Assessment, Option, Question, QuestionConcept
from subjects.models import Concept, LearningResource, MisconceptionRule, Subject, Topic

User = get_user_model()
DEMO_PASSWORD = "knowwise-demo-123"  # demo accounts only; change or delete in real use

CONCEPTS = [
    {
        "name": "Redundancy",
        "explanation": "Redundancy means the same piece of data is stored in several places. It wastes space and can leave inconsistent copies.",
        "keywords": "redundancy\nredundant\nduplicate data\nduplicate\nsame data\nsame information\nrepeated data\nrepeated information\nstored multiple times",
        "rules": [("makes queries faster", "Normalization mainly reduces redundancy and anomalies. It can even slow some queries because of extra joins.")],
        "resource": ("Why duplicate data is a problem", "Storing a customer's address in every order row means one change must be made many times. Normalization keeps each fact in one place."),
    },
    {
        "name": "Insertion anomaly",
        "explanation": "An insertion anomaly happens when a new fact cannot be recorded without adding unrelated data, such as adding a course before any student has enrolled.",
        "keywords": "insertion anomaly\ninsert anomaly\ncannot add\ncannot insert\nunable to insert\ninsertion problem",
        "rules": [],
        "resource": ("Insertion anomaly: a worked example", "In one table of Student-Course rows you cannot add a new course until a student enrols, because the student columns would be empty."),
    },
    {
        "name": "Deletion anomaly",
        "explanation": "A deletion anomaly happens when removing one record also destroys other useful facts, such as losing course details when the last student leaves.",
        "keywords": "deletion anomaly\ndelete anomaly\nlose data\nlost data\nlosing data\nunintended loss\ndeleting a row",
        "rules": [],
        "resource": ("Deletion anomaly: a worked example", "If the last student of a course is deleted, the course name and teacher disappear with that row."),
    },
    {
        "name": "Update anomaly",
        "explanation": "An update anomaly happens when repeated data must be changed in many rows. If one copy is missed the data becomes inconsistent.",
        "keywords": "update anomaly\nmodification anomaly\ninconsistent\ninconsistency\nchange in many rows\nupdate every copy",
        "rules": [],
        "resource": ("Update anomaly: a worked example", "A teacher's phone number stored in 30 rows is changed in 29. Queries now return two different numbers."),
    },
]


class Command(BaseCommand):
    help = "Create demo accounts and a small DBMS / Normalization dataset."

    def handle(self, *args, **options):
        teacher, _ = User.objects.get_or_create(
            username="teacher1", defaults={"role": "teacher", "is_staff": True, "email": "teacher1@example.com"}
        )
        teacher.set_password(DEMO_PASSWORD)
        teacher.save()
        teacher.user_permissions.set(
            Permission.objects.filter(content_type__app_label__in=["subjects", "assessments"])
        )
        for name in ("student1", "student2"):
            student, _ = User.objects.get_or_create(username=name, defaults={"role": "student"})
            student.set_password(DEMO_PASSWORD)
            student.save()

        subject, _ = Subject.objects.get_or_create(
            name="Database Management Systems", defaults={"teacher": teacher, "description": "Core DBMS concepts."}
        )
        topic, _ = Topic.objects.get_or_create(subject=subject, name="Normalization")
        concepts = {}
        for item in CONCEPTS:
            concept, created = Concept.objects.get_or_create(
                topic=topic, name=item["name"],
                defaults={"explanation": item["explanation"], "keywords": item["keywords"]},
            )
            concepts[item["name"]] = concept
            if created:
                for pattern, correction in item["rules"]:
                    MisconceptionRule.objects.create(concept=concept, pattern=pattern, correction=correction)
                title, content = item["resource"]
                LearningResource.objects.create(concept=concept, title=title, content=content, resource_type="example")

        assessment, created = Assessment.objects.get_or_create(
            topic=topic, title="Normalization quick check",
            defaults={"instructions": "Answer in your own words. Short, clear answers are fine."},
        )
        if created:
            q1 = Question.objects.create(assessment=assessment, text="Which problem does normalization mainly reduce?",
                                         question_type="mcq", marks=1, order=1)
            for text, ok in [("Data redundancy", True), ("Network latency", False),
                             ("Disk fragmentation", False), ("Query parsing time", False)]:
                Option.objects.create(question=q1, text=text, is_correct=ok)
            q2 = Question.objects.create(assessment=assessment, question_type="written", marks=4, order=2,
                                         text="In your own words, why do we normalize a database?")
            for name in CONCEPTS_ORDER:
                QuestionConcept.objects.create(question=q2, concept=concepts[name], weight=1)
            q3 = Question.objects.create(assessment=assessment, question_type="written", marks=3, order=3,
                                         text="Explain what an update anomaly is and give a short example.")
            QuestionConcept.objects.create(question=q3, concept=concepts["Update anomaly"], weight=2)
            QuestionConcept.objects.create(question=q3, concept=concepts["Redundancy"], weight=1)

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"Teacher: teacher1 / {DEMO_PASSWORD}")
        self.stdout.write(f"Students: student1, student2 / {DEMO_PASSWORD}")


CONCEPTS_ORDER = [c["name"] for c in CONCEPTS]
