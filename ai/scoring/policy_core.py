"""Experimental, explicitly configured scoring policy; not production recruitment code.
No LLM. Role/degree/skills rules must be reviewed per job. Evidence is a CV assertion, not external verification.
"""
from datetime import date
import re
from ai.parsing.sections import split_sections

def norm(x):return ' '.join(x.casefold().split())
NEGATIVE = re.compile(r"경험\s*(?:없|하지)|사용\s*(?:안|하지\s*않|하지\s*못)|사용\s*한\s*적\s*없|미사용|not\s+used|never\s+used|no\s+experience", re.I)

def term(x,s):return bool(re.search(r'(?<![a-z0-9+#])'+re.escape(norm(x))+r'(?![a-z0-9+#])',norm(s)))
def verified(entries,text):return [e for e in entries if e.get('source') and e['source'] in text]
def month(s):
 y,m=map(int,s.split('-'));return y*12+m-1

def experience(p,v,today,complete):
 text=v['cv_text'];entries=verified(v['profile']['experiences'],text);target=p['months'];ed=verified(v['profile']['education'],text);exceptions=p.get('degree_exceptions',{});degree_evidence=[]
 for e in ed:
  if e.get('degree') in exceptions and term(e['degree'],e['source']):
   target=min(target,exceptions[e['degree']]);degree_evidence.append(e['source'])
 matching=[e for e in entries if norm(e['role']) in {norm(r) for r in [*p['roles'], *p.get('reviewed_role_aliases', [])]} and term(e['role'],e['source'])];periods=set();ev=[]
 for e in matching:
  if not e.get('start') or e['start'].replace('-', '.') not in e['source'] and e['start'] not in e['source']:continue
  if e.get('end') and e['end'].replace('-', '.') not in e['source'] and e['end'] not in e['source']:continue
  if not e.get('end') and not re.search(r'현재|재직\s*중|present|current', e['source'], re.I):continue
  start=month(e['start']);end=min(month(e.get('end') or today.strftime('%Y-%m')),month(today.strftime('%Y-%m')))
  if start<=end:periods.update(range(start,end+1));ev.append(e['source'])
 n=len(periods);state='met' if n>=target else 'not_met' if complete else 'unknown'
 return dict(score=min(100,round(100*n/target)),qualification=state,evidence=ev+degree_evidence,method='policy:scoped_months',reason=f'{n} distinct relevant months / {target} required; role map explicit',details={'related_months':n,'target_months':target})

def skill(p,v,complete):
 text=v['cv_text'];entries=verified(v['profile']['experiences']+v['profile']['projects'],text);lines=text.splitlines();listed=[];traces=[]
 for t in p['skills']:
  mentions=[l for l in lines if term(t,l) and not l.startswith('[가상 지원자') and not NEGATIVE.search(norm(l))];uses=[]
  for e in entries:
   src=e['source'];desc=e.get('description','')
   if term(t,src) and (not p.get('action_terms') or any(term(a,src) for a in p['action_terms'])) and not NEGATIVE.search(norm(src)):uses.append(src)
  uses=list(dict.fromkeys(uses));score=min(100,70+10*len(uses)) if mentions else 0;met=bool(uses if p.get('use_required') else mentions);traces.append(dict(skill=t,score=score,met=met,evidence=list(dict.fromkeys(mentions[:1]+uses))))
 if p['logic']=='any':
  best=max(traces,key=lambda a:(a['met'],a['score']));score=best['score'];met=any(x['met'] for x in traces);ev=best['evidence']
 elif p['logic']=='all':
  score=round(sum(x['score'] for x in traces)/len(traces));met=all(x['met'] for x in traces);ev=[e for x in traces for e in x['evidence']]
 elif p['logic']=='single' and len(traces)==1:score=traces[0]['score'];met=traces[0]['met'];ev=traces[0]['evidence']
 else:raise ValueError('Unresolved skill logic: configure or abstain')
 return dict(score=score,qualification='met' if met else 'not_met' if complete else 'unknown',evidence=list(dict.fromkeys(ev)),method='policy:skill_'+p['logic'],reason='Explicit logic; use bonus from verified work/project lines only',details={'alternatives':traces})

def interview(p,v):
 tail=[line for section in split_sections(v['cv_text']) if section.key=='summary' for line in section.text.splitlines()];matched=[l for l in tail if any(term(t,l) for t in p['topics'])];concrete=[l for l in matched if any(term(t,l) for t in p['action_terms']) and any(term(t,l) for t in p['outcome_terms'])]
 return dict(score=None,qualification='unknown',evidence=concrete or matched,method='policy:interview_only',reason='Self-report requires interview confirmation; no Fit contribution',details={'flag':'potential_concrete_evidence' if concrete else 'self_claim' if matched else 'not_documented','interview_prompt':'관련 경험에서 본인의 행동, 대안, 결과 및 검증 방법을 설명해 주세요.'})

def evaluate(criteria,v,policies,today=date(2026,11,29),complete_synthetic=False):
 assert {str(c['id']) for c in criteria}==set(policies)
 results=[];scores={};weights={};qual=[]
 for c in criteria:
  k=str(c['id']);p=policies[k];typ=p['type'];r=experience(p,v,today,complete_synthetic) if typ=='experience' else skill(p,v,complete_synthetic) if typ=='skill' else interview(p,v) if typ=='interview' else None
  if r is None:raise ValueError('Unsupported policy; do not invent a score')
  assert all(q in v['cv_text'] for q in r['evidence']);r.update(criterion_id=c['id'],required=p['required']);results.append(r);scores[k]=r['score']
  if r['score'] is not None:weights[k]=c['weight']
  if p['required']:qual.append(r['qualification'])
 fit=round(sum(weights[k]*scores[k] for k in weights)/sum(weights.values()),1) if sum(weights.values()) else None
 return dict(candidate_id=v['candidate_id'],criterion_scores=scores,fit=fit,qualification='not_met' if 'not_met' in qual else 'unknown' if 'unknown' in qual or not qual else 'met',scored_weight=sum(weights.values()),results=results)

def pair(ch,rows):
 a,b=rows[ch['left']],rows[ch['right']];k=ch['criterion_id'];x=a['fit'] if k=='fit' else a['criterion_scores'][str(k)];y=b['fit'] if k=='fit' else b['criterion_scores'][str(k)];status='not_evaluable_policy_changed' if x is None or y is None else 'pass' if (x==y if ch['relation']=='eq' else x>y) else 'fail';return {**ch,'left_score':x,'right_score':y,'status':status}
