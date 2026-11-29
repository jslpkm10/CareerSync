import { useState } from 'react';
import { api } from '@/api/client';
import { errorText } from '@/api/errors';
import type { EvaluationOut } from '@/types/application';
import type { PolicyPreviewResult } from '@/types/policyPreview';
import w from '@/styles/workspace.module.css';

const stateText = { met: 'Evidence supports condition', not_met: 'Condition not met', unknown: 'Review needed' };

export default function PolicyPreview({ evaluation }: { evaluation: EvaluationOut }) {
  const [draft, setDraft] = useState(() => JSON.stringify({ criteria: Object.fromEntries(
    evaluation.items.map((item) => [String(item.criterion_id), {
      criterion_signature: [item.name, item.description, item.category],
      required: null, type: 'REVIEW_AND_REPLACE',
    }])
  ) }, null, 2));
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<PolicyPreviewResult | null>(null);

  async function run() {
    setBusy(true);
    setError('');
    setResult(null);
    try {
      const input = JSON.parse(draft);
      setResult(await api.policyPreview(evaluation.application_id, { criteria: input.criteria, confirmed: true }));
    } catch (e) {
      setError(e instanceof SyntaxError ? 'Invalid JSON.' : errorText(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <details className={w.cardCompact}>
      <summary>Experimental policy preview (does not change ranking)</summary>
      <p className={w.mutedCaption}>Review every current criterion against the job posting before submitting. No required flags or rules are inferred. CV claims are not proof of qualification.</p>
      <p className={w.mutedCaption}>Supported rules: skill (skills, logic: any/all/single, use_required, action_terms); experience (roles, months, reviewed_role_aliases, degree_exceptions); interview (topics, action_terms, outcome_terms, required: false). Replace the placeholders below with explicit rules. All current eligible criterion IDs and signatures must match.</p>
      <label>
        Reviewed policy JSON
        <textarea aria-label="Reviewed policy JSON" rows={10} value={draft} disabled={busy}
          style={{ display: 'block', width: '100%', fontFamily: 'monospace' }}
          onChange={(e) => { setDraft(e.target.value); setConfirmed(false); setResult(null); }} />
      </label>
      <label style={{ display: 'block', marginTop: 8 }}>
        <input type="checkbox" checked={confirmed} disabled={busy} onChange={(e) => setConfirmed(e.target.checked)} />
        I reviewed these rules and their relevance to the current job.
      </label>
      <button type="button" className={w.btnOutline} disabled={busy || !confirmed} onClick={() => void run()}>
        {busy ? 'Running…' : 'Preview policy'}
      </button>
      {error && <p role="alert">{error}</p>}
      {result && (
        <div className={w.stackSm} aria-live="polite">
          <p>Existing Fit: {result.existing_fit ?? '—'} · Preview Fit: {result.fit ?? '—'}</p>
          <strong>Required conditions: {stateText[result.qualification]}</strong>
          <p className={w.mutedCaption}>{result.notice}</p>
          {result.results.map((item) => (
            <article key={item.criterion_id} className={w.cardCompact}>
              <strong>{evaluation.items.find((c) => c.criterion_id === item.criterion_id)?.name ?? item.criterion_id}</strong>
              <p>{item.required ? 'Required · ' + stateText[item.qualification] : 'Optional'} · {item.score == null ? 'Interview only' : item.score + '/100'}</p>
              <p className={w.mutedCaption}>{item.reason}</p>
              {item.evidence.map((quote, index) => <blockquote key={index}>{quote}</blockquote>)}
              {item.details?.interview_prompt && <p>{item.details.interview_prompt}</p>}
            </article>
          ))}
        </div>
      )}
    </details>
  );
}
