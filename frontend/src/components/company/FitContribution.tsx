import type { ApplicantRow, EvaluationOut } from '@/types/application';
import w from '@/styles/workspace.module.css';

export default function FitContribution({ row, evaluation }: { row: ApplicantRow; evaluation: EvaluationOut }) {
  if (evaluation.status !== 'done' || evaluation.fit == null || row.rank == null) return null;
  const items = evaluation.items
    .filter((item) => item.fit_contribution != null && Number.isFinite(item.fit_contribution))
    .sort((a, b) => (b.fit_contribution ?? 0) - (a.fit_contribution ?? 0));
  if (!items.length) return null;
  const total = items.reduce((sum, item) => sum + (item.fit_contribution ?? 0), 0);
  return (
    <section className={w.cardCompact} aria-label="Fit contribution and ranking">
      <h3 className={w.sectionTitleSm}>Rank #{row.rank} · Fit {evaluation.fit.toFixed(1)} / 100</h3>
      <p className={w.mutedCaption}>
        Ranking: Fit descending, then number of criteria scoring at least 75, then earlier application.
        Strong criteria: {row.strong_count}. Required-gate status is shown separately and does not alter applicant ranking.
      </p>
      <div style={{ display: 'grid', gap: 12 }}>
        {items.map((item) => {
          const points = item.fit_contribution ?? 0;
          return (
            <div key={item.criterion_id} style={{ display: 'grid', gap: 4 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                <strong>{item.name}</strong>
                <span>{points.toFixed(2)} pts</span>
              </div>
              <progress aria-label={item.name + ' contribution out of 100'} max={100}
                value={Math.max(0, Math.min(100, points))} style={{ width: '100%' }} />
              <span className={w.mutedCaption}>Score {item.score}/100 · effective weight {item.weight}%</span>
            </div>
          );
        })}
      </div>
      <p className={w.mutedCaption}>Total contribution: {total.toFixed(1)} points (display rounding may differ). Missing scores count as zero.</p>
    </section>
  );
}
