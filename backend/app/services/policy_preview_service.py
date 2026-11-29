"""Recruiter-owned application policy preview. No database writes, no LLM or ranking changes."""
from datetime import date
from ai.scoring.types import Candidate, Criterion
from ai.scoring.requirement_policy import score_with_reviewed_policy
from app.core.errors import AppError
from app.schemas.policy_preview import PolicyPreviewIn
from app.services import application_service, criteria_service, cv_service, evaluation_service

def preview(db, user, application_id: int, body: PolicyPreviewIn) -> dict:
    application = application_service.get_owned(db, user, application_id)
    if application.seeker.consent_ai_at is None:
        raise AppError(409, "AI_CONSENT_WITHDRAWN", "The applicant withdrew AI analysis consent.")
    loaded = criteria_service.load_for_scoring(db, application.job_id)
    criteria = [Criterion(c.id, c.name, c.description, c.category, c.effective_weight) for c in loaded.items]
    rules = {key: value.model_dump(mode="json") for key, value in body.criteria.items()}
    for rule in rules.values():
        terms = [t for key in ("skills", "roles", "reviewed_role_aliases", "topics", "action_terms", "outcome_terms") for t in rule.get(key, [])]
        if any(not t.strip() or not criteria_service.check(t, "").allowed for t in terms):
            raise AppError(422, "POLICY_BLOCKED", "A policy term is empty or blocked.")
    candidate = Candidate(cv_service.to_profile_data(application.cv_profile), application.cv_profile.document.masked_text or "")
    try:
        result = score_with_reviewed_policy(criteria, candidate, {"status": "reviewed", "reviewer": str(user.id), "criteria": rules}, today=date.today())
    except (ValueError, TypeError, KeyError, AssertionError):
        raise AppError(422, "INVALID_POLICY", "Review the criterion mapping and policy rules.") from None
    existing_fit, _ = evaluation_service.fit_of(application_service._evaluation(db, application), {c.id: c.weight for c in criteria})
    return {"mode": "shadow_preview", "existing_fit": existing_fit, **result,
            "notice": "Preview only. No scores or ranks changed. CV claims are not independently verified; missing evidence requires review."}
