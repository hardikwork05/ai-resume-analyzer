import type { ScoreBreakdown } from '@/lib/api';

const LABELS: Record<keyof ScoreBreakdown, string> = {
  structure: 'Structure',
  skills: 'Skills',
  experience: 'Experience',
  education: 'Education',
  projects: 'Projects',
  ats: 'Parsability',
};

/**
 * The score, broken out by what produced it.
 *
 * A single number tells a candidate they failed without telling them where, so
 * the same information is shown per section. The bar is the unit: full width is
 * the ceiling, and the fill is how close that section got.
 */
export function SectionBars({ breakdown }: { breakdown: ScoreBreakdown }) {
  const rows = Object.entries(breakdown) as [keyof ScoreBreakdown, number][];

  return (
    <ul className="space-y-3">
      {rows.map(([key, value]) => {
        const tone = value >= 75 ? 'var(--good)' : value >= 50 ? 'var(--signal)' : 'var(--warn)';
        return (
          <li key={key}>
            <div className="mb-1.5 flex items-baseline justify-between">
              <span className="text-[13px] text-[var(--text)]">{LABELS[key]}</span>
              <span className="readout text-[12.5px]" style={{ color: tone }}>
                {Math.round(value)}
              </span>
            </div>
            <div className="h-[5px] overflow-hidden rounded-full" style={{ background: 'var(--hairline)' }}>
              <div
                className="h-full rounded-full"
                style={{
                  width: `${Math.max(0, Math.min(100, value))}%`,
                  background: tone,
                  transition: 'width 900ms cubic-bezier(.22,.8,.3,1)',
                }}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
