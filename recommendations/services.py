from nlp_engine.scoring import priority


def _build(lowest, limit):
    items = []
    for concept, result in sorted(lowest.values(), key=lambda cr: (cr[1].score, cr[0].name)):
        if result.score >= 1.0:
            continue
        items.append(
            {
                "concept": concept,
                "status": result.status,
                "label": result.get_status_display(),
                "css_class": result.css_class,
                "priority": priority(result.score * 100),
                "resources": list(concept.resources.all()),
            }
        )
    return items[:limit]


def recommendations_for_results(results, limit=6):
    """Rank weak concepts from one attempt (lowest score first) and attach resources."""
    lowest = {}
    for r in results:
        current = lowest.get(r.concept_id)
        if current is None or r.score < current[1].score:
            lowest[r.concept_id] = (r.concept, r)
    return _build(lowest, limit)


def student_recommendations(student, limit=5):
    """Use the student's most recent result for each concept."""
    from assessments.models import ConceptResult

    latest = {}
    qs = (
        ConceptResult.objects.filter(answer__attempt__student=student)
        .select_related("concept")
        .prefetch_related("concept__resources")
        .order_by("-answer__attempt__submitted_at", "-id")
    )
    for r in qs:
        latest.setdefault(r.concept_id, (r.concept, r))
    return _build(latest, limit)
