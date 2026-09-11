/**
 * The score, as an arc.
 *
 * A number alone does not say whether 62 is good. The arc gives it a ceiling to
 * sit against, and the band colour says how to read it without a legend.
 */
export function ScoreArc({ value, label }: { value: number; label: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  const R = 62;
  const CIRC = Math.PI * R; // half turn
  const tone =
    clamped >= 75 ? 'var(--good)' : clamped >= 50 ? 'var(--signal)' : 'var(--warn)';

  return (
    <div className="flex flex-col items-center">
      <svg width="164" height="96" viewBox="0 0 164 96" role="img" aria-label={`${label}: ${clamped} out of 100`}>
        <path
          d="M 20 84 A 62 62 0 0 1 144 84"
          fill="none"
          stroke="var(--hairline)"
          strokeWidth="9"
          strokeLinecap="round"
        />
        <path
          d="M 20 84 A 62 62 0 0 1 144 84"
          fill="none"
          stroke={tone}
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={CIRC}
          strokeDashoffset={CIRC - (clamped / 100) * CIRC}
          style={{ transition: 'stroke-dashoffset 900ms cubic-bezier(.22,.8,.3,1)' }}
        />
        <text
          x="82" y="74"
          textAnchor="middle"
          className="readout display"
          style={{ fontSize: 34, fill: 'var(--text)' }}
        >
          {Math.round(clamped)}
        </text>
      </svg>
      <p className="mt-1 text-[12.5px] text-[var(--dim)]">{label}</p>
    </div>
  );
}
