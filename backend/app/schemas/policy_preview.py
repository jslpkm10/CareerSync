"""Explicit recruiter-confirmed rules for a read-only comparison, not saved hiring policy."""
from typing import Annotated, Literal
from pydantic import BaseModel, Field

Term = Annotated[str, Field(min_length=1, max_length=100)]
Terms = Annotated[list[Term], Field(min_length=1, max_length=30)]
OptionalTerms = Annotated[list[Term], Field(max_length=30)]
Months = Annotated[int, Field(ge=1, le=360)]

class RuleBase(BaseModel):
    criterion_signature: tuple[str, str, str]
    required: bool

class SkillRule(RuleBase):
    type: Literal["skill"]
    skills: Terms
    logic: Literal["single", "any", "all"]
    use_required: bool = True
    action_terms: OptionalTerms = Field(default_factory=list)

class ExperienceRule(RuleBase):
    type: Literal["experience"]
    roles: Terms
    reviewed_role_aliases: OptionalTerms = Field(default_factory=list)
    months: Months
    degree_exceptions: dict[Literal["High School", "Associate", "Bachelor", "Master", "Doctorate"], Months] = Field(default_factory=dict)

class InterviewRule(RuleBase):
    type: Literal["interview"]
    topics: Terms
    action_terms: Terms
    outcome_terms: Terms

Rule = Annotated[SkillRule | ExperienceRule | InterviewRule, Field(discriminator="type")]

class PolicyPreviewIn(BaseModel):
    confirmed: Literal[True]
    criteria: dict[str, Rule] = Field(min_length=1, max_length=10)
