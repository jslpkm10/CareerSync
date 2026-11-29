"""The preview uses the owner's actual criteria and never changes existing scores or rank."""
from sqlalchemy import select
from app.models import JobCriterion
from .test_required_gate_api import ZERO_CV, _job, _seeker, _finish, _stored_scores, queued


def test_policy_preview_keeps_scores_and_rank(client, db, world, queued):
    job = _job(client, world, 3)
    _, seeker_h, cv = _seeker(client, db, "policy-preview@seeker.test", "테스트", ZERO_CV)
    assert client.post(f"/api/jobs/{job}/applications", headers=seeker_h).status_code == 201
    _finish(db, job, cv, 90)
    rh = world["recruiter"]
    list_url = f"/api/jobs/{job}/applications"
    before = client.get(list_url, headers=rh).json()
    app_id = before["items"][0]["application_id"]
    before_scores = _stored_scores(db)
    mapping = {}
    for c in db.scalars(select(JobCriterion).where(JobCriterion.job_id == job)):
        mapping[str(c.id)] = {
            "criterion_signature": [c.name, c.description, c.category],
            "required": True, "type": "skill", "skills": ["Java", "Kotlin"],
            "logic": "any", "use_required": False,
        }
    url = f"/api/applications/{app_id}/policy-preview"
    assert client.post(url, headers=seeker_h, json={"confirmed": True, "criteria": mapping}).status_code in (403, 404)
    assert client.post(url, headers=rh, json={"confirmed": False, "criteria": mapping}).status_code == 422
    result = client.post(url, headers=rh, json={"confirmed": True, "criteria": mapping})
    assert result.status_code == 200, result.text
    assert result.json()["mode"] == "shadow_preview"
    assert result.json()["existing_fit"] == 90
    assert result.json()["qualification"] == "met"
    assert _stored_scores(db) == before_scores
    assert client.get(list_url, headers=rh).json() == before
