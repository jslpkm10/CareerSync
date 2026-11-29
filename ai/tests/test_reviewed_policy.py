from datetime import date

import pytest
from ai.parsing.profile import CvProfile
from ai.parsing.sections import split_sections
from ai.scoring.requirement_policy import score_with_reviewed_policy
from ai.scoring.types import Candidate, Criterion


def test_summary_does_not_count_as_project():
    sections = split_sections("프로젝트\n작업 기록\n자기소개서\nJava 학습 경험")
    assert [(s.key, s.text) for s in sections] == [("project", "작업 기록"), ("summary", "Java 학습 경험")]


def test_reviewed_alternative_skill_and_unknown():
    criterion = Criterion(1, "Alternative skills", "Java or Kotlin", "skill", 100)
    policy = {"status": "reviewed", "reviewer": "test", "criteria": {"1": {
        "criterion_signature": [criterion.name, criterion.description, criterion.category],
        "type": "skill", "logic": "any", "skills": ["Java", "Kotlin"],
        "required": True, "use_required": False,
    }}}
    candidate = Candidate(CvProfile(), "보유 기술\nJava")
    out = score_with_reviewed_policy([criterion], candidate, policy, today=date(2026, 11, 29))
    assert out["qualification"] == "met"
    assert out["fit"] == 70
    missing = score_with_reviewed_policy([criterion], Candidate(CvProfile(), "기술\nPython"), policy)
    assert missing["qualification"] == "unknown"
    with pytest.raises(ValueError):
        score_with_reviewed_policy([criterion], candidate, {**policy, "status": "draft"})
    with pytest.raises(ValueError):
        score_with_reviewed_policy([Criterion(1, "Changed", "", "skill", 100)], candidate, policy)


def test_recruiter_verification_is_grounded_in_summary():
    from ai.career.interview import CriterionInfo
    from ai.career.verification import generate_questions
    cv = "자기소개서\n협동심을 발휘하여 팀의 의견 차이를 조정했습니다."
    criteria = [CriterionInfo(1, "협동심", "other", "팀 갈등 조정")]
    questions, method = generate_questions("기획", "협동심", criteria, cv, [], None)
    assert method == "rules"
    assert questions and questions[0].criterion_id == 1
    assert questions[0].cv_quote in cv
    assert "not proof" in questions[0].reason
