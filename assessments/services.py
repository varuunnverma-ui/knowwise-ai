from django.conf import settings
from django.db import transaction

from nlp_engine.engine import ANALYSIS_VERSION, ConceptSpec, analyze
from nlp_engine.scoring import coverage

from .models import Answer, Attempt, ConceptResult, Question


def _specs(question):
    specs = []
    for link in question.concept_links.all():
        c = link.concept
        specs.append(
            ConceptSpec(
                id=c.id,
                name=c.name,
                explanation=c.explanation,
                keywords=c.keyword_list(),
                rules=[(r.pattern, r.correction) for r in c.rules.all()],
                weight=link.weight,
            )
        )
    return specs


def validate_submission(assessment, post):
    errors = []
    for q in assessment.questions.filter(question_type=Question.Type.WRITTEN):
        if len(post.get(f"q_{q.id}", "")) > settings.MAX_ANSWER_CHARS:
            errors.append(f"Answers can be at most {settings.MAX_ANSWER_CHARS} characters.")
            break
    return errors


@transaction.atomic
def submit_attempt(student, assessment, post):
    questions = assessment.questions.prefetch_related(
        "options", "concept_links__concept__rules"
    )
    attempt = Attempt.objects.create(student=student, assessment=assessment)
    mcq_score = mcq_total = 0.0
    pairs = []
    for q in questions:
        raw = post.get(f"q_{q.id}", "")
        if q.question_type == Question.Type.MCQ:
            chosen = next((o for o in q.options.all() if str(o.id) == raw), None)
            score = float(q.marks) if chosen and chosen.is_correct else 0.0
            Answer.objects.create(attempt=attempt, question=q, selected_option=chosen, score=score)
            mcq_score += score
            mcq_total += q.marks
            continue
        text = raw.strip()
        specs = _specs(q)
        evidence = analyze(text, specs)
        weights = {s.id: s.weight for s in specs}
        k = coverage((weights[e.concept_id], e.score) for e in evidence)
        answer = Answer.objects.create(
            attempt=attempt, question=q, response=text,
            score=round(q.marks * k / 100, 2), analysis_version=ANALYSIS_VERSION,
        )
        ConceptResult.objects.bulk_create(
            ConceptResult(
                answer=answer, concept_id=e.concept_id, status=e.status,
                similarity_score=e.similarity, score=e.score,
                weight=weights[e.concept_id], feedback=e.feedback,
            )
            for e in evidence
        )
        pairs.extend((weights[e.concept_id], e.score) for e in evidence)
    attempt.mcq_score, attempt.mcq_total = mcq_score, mcq_total
    attempt.coverage = coverage(pairs) if pairs else None
    attempt.save()
    return attempt
