"""Opt-in shadow scoring adapter. Never modifies persisted applicant evaluation or ranking."""
from datetime import date
from .policy_core import evaluate

def score_with_reviewed_policy(criteria, candidate, policy, *, today=None):
    criteria = list(criteria)
    if policy.get('status') != 'reviewed' or not str(policy.get('reviewer','')).strip():
        raise ValueError('Explicit policy review required')
    rules = policy.get('criteria', {})
    ids = [str(c.id) for c in criteria]
    if len(set(ids)) != len(ids) or set(ids) != set(rules):
        raise ValueError('Policy must cover exact criterion IDs')
    for c in criteria:
        r = rules[str(c.id)]
        if r.get('criterion_signature') != [c.name,c.description,c.category]:
            raise ValueError(f'Stale policy for criterion {c.id}')
        if type(r.get('required')) is not bool or c.weight < 0:
            raise ValueError('Invalid required flag or weight')
        t=r.get('type')
        if t=='experience':
            if not r.get('roles') or type(r.get('months')) is not int or r['months']<=0 or any(type(n) is not int or n<=0 for n in r.get('degree_exceptions',{}).values()):raise ValueError('Invalid experience policy')
        elif t=='skill':
            if not r.get('skills') or r.get('logic') not in ('any','all','single') or (r['logic']=='single' and len(r['skills'])!=1):raise ValueError('Unresolved skill policy')
        elif t=='interview':
            if r['required'] or not all(r.get(k) for k in ['topics','action_terms','outcome_terms']):raise ValueError('Interview-only must be optional and mapped')
        else:raise ValueError('Unsupported policy; manual review required')
    if sum(c.weight for c in criteria)<=0:raise ValueError('No positive weight')
    profile=candidate.profile.model_dump(mode='json')
    v={'candidate_id':'shadow','cv_text':candidate.text,'profile':profile}
    return evaluate([{'id':c.id,'name':c.name,'description':c.description,'category':c.category,'weight':c.weight} for c in criteria],v,rules,today=today or date.today(),complete_synthetic=False)
