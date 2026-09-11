import { useEffect, useRef, useState } from 'react';
import { FileUp, Loader2, AlertCircle } from 'lucide-react';
import { api, getToken, setToken, type Analysis, type JobMatch, type ResumeMeta } from '@/lib/api';
import { ScanStage } from '@/components/ScanStage';
import { ScoreArc } from '@/components/ScoreArc';
import { SkillChip } from '@/components/SkillChip';
import { SectionBars } from '@/components/SectionBars';

/** Local demo identity. A real deployment puts a real sign-in in front of this. */
const DEMO = { email: 'demo@example.com', password: 'demo12345', name: 'Demo User' };

export default function App() {
  const [ready, setReady] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  const [resume, setResume] = useState<ResumeMeta | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [jd, setJd] = useState('');
  const [match, setMatch] = useState<JobMatch | null>(null);
  const [matching, setMatching] = useState(false);

  const fileInput = useRef<HTMLInputElement>(null);

  // Sign in once so the demo opens straight onto the working product.
  useEffect(() => {
    (async () => {
      try {
        if (!getToken()) {
          await api.register(DEMO.email, DEMO.password, DEMO.name).catch(() => undefined);
          const { access_token } = await api.login(DEMO.email, DEMO.password);
          setToken(access_token);
        }
        const existing = await api.listResumes().catch(() => []);
        if (existing.length) setResume(existing[0]);
        setReady(true);
      } catch (e) {
        setAuthError(e instanceof Error ? e.message : 'Could not reach the API');
      }
    })();
  }, []);

  async function onFile(file: File) {
    setBusy(true);
    setError(null);
    setAnalysis(null);
    setMatch(null);
    try {
      const { resume: meta } = await api.uploadResume(file);
      setResume(meta);
      setAnalysis(await api.analyze(meta.id));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Upload failed');
    } finally {
      setBusy(false);
    }
  }

  async function runMatch() {
    if (!resume || jd.trim().length < 50) return;
    setMatching(true);
    setError(null);
    try {
      setMatch(await api.match(resume.id, jd));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Match failed');
    } finally {
      setMatching(false);
    }
  }

  const phase = busy ? 'scanning' : analysis ? 'done' : 'idle';

  if (authError) {
    return (
      <main className="mx-auto flex min-h-screen max-w-[460px] flex-col justify-center px-6">
        <AlertCircle size={20} className="mb-4 text-[var(--bad)]" />
        <h1 className="display text-[26px]">The API is not answering</h1>
        <p className="mt-3 text-[14px] leading-relaxed text-[var(--dim)]">{authError}</p>
        <p className="mt-4 text-[13px] leading-relaxed text-[var(--dim)]">
          Start it with <code className="text-[var(--text)]">uvicorn app.main:app --port 8020</code>, and
          make sure MongoDB is running.
        </p>
      </main>
    );
  }

  return (
    <div className="min-h-screen">
      {/* Hero: the page, and the machine reading it */}
      <section className="relative overflow-hidden border-b border-[var(--hairline)]">
        <div className="mx-auto grid max-w-[1180px] items-center gap-10 px-6 py-16 md:grid-cols-[1.15fr_0.85fr] md:py-24">
          <div className="relative z-10">
            <h1 className="display max-w-[13ch] text-[42px] md:text-[62px]">
              The filter never tells you why.
            </h1>
            <p className="mt-6 max-w-[52ch] text-[15px] leading-relaxed text-[var(--dim)]">
              Applicant tracking systems parse your resume, score it, and reject it without a
              word. This reads the same document the same way and shows you the result, section
              by section, and against any job you paste in.
            </p>

            <div className="mt-9 flex flex-wrap items-center gap-3">
              <button
                type="button"
                disabled={!ready || busy}
                onClick={() => fileInput.current?.click()}
                className="inline-flex items-center gap-2 rounded-[6px] px-4 py-2.5 text-[13.5px] font-medium transition-opacity disabled:opacity-40"
                style={{ background: 'var(--signal)', color: '#04211D' }}
              >
                {busy ? <Loader2 size={15} className="animate-spin" /> : <FileUp size={15} />}
                {busy ? 'Reading…' : resume ? 'Analyse another resume' : 'Analyse my resume'}
              </button>
              <span className="text-[12.5px] text-[var(--dim)]">PDF or DOCX</span>
              <input
                ref={fileInput}
                type="file"
                accept=".pdf,.docx"
                className="sr-only"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) void onFile(f);
                  e.target.value = '';
                }}
              />
            </div>

            {resume && (
              <p className="mt-4 text-[12.5px] text-[var(--dim)]">
                Reading <span className="text-[var(--text)]">{resume.filename}</span> ·{' '}
                <span className="readout">{resume.text_length.toLocaleString()}</span> characters parsed
              </p>
            )}
            {error && (
              <p className="mt-4 max-w-[52ch] rounded-[6px] border border-[var(--bad)] bg-[#1D1012] px-3.5 py-2.5 text-[13px] text-[var(--bad)]">
                {error}
              </p>
            )}
          </div>

          <div className="relative h-[340px] md:h-[440px]">
            <ScanStage phase={phase} />
          </div>
        </div>
      </section>

      {/* What the parser found */}
      {analysis && (
        <section className="border-b border-[var(--hairline)]">
          <div className="mx-auto max-w-[1180px] px-6 py-12">
            <h2 className="display mb-8 text-[24px]">What the parser found</h2>

            <div className="grid gap-10 lg:grid-cols-[auto_minmax(0,1fr)_minmax(0,1.1fr)] lg:items-start">
              <div className="flex flex-col items-center gap-6">
                <ScoreArc value={analysis.overall_score} label="Overall" />
              </div>

              <SectionBars breakdown={analysis.breakdown} />

              <div className="grid gap-7 sm:grid-cols-2">
                <Column title="Working" items={analysis.strengths} tone="var(--good)" empty="Nothing stood out." />
                <Column title="Fix next" items={[...analysis.weaknesses, ...analysis.recommendations]} tone="var(--signal)" empty="No changes suggested." />
              </div>
            </div>

            {analysis.detected_skills.length > 0 && (
              <div className="mt-9 border-t border-[var(--hairline)] pt-7">
                <p className="mb-3 text-[12.5px] text-[var(--dim)]">
                  Skills the parser recognised, <span className="readout text-[var(--text)]">{analysis.detected_skills.length}</span> in total
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.detected_skills.map((s) => (
                    <SkillChip key={s} name={s} state="have" />
                  ))}
                </div>
              </div>
            )}

            {analysis.ats_issues.length > 0 && (
              <div
                className="mt-10 rounded-[7px] border px-5 py-4"
                style={{ borderColor: 'rgba(230,184,77,0.28)', background: 'rgba(230,184,77,0.05)' }}
              >
                <p className="mb-2 text-[13px]" style={{ color: 'var(--warn)' }}>
                  Parsing problems, which cost you before a person ever reads it
                </p>
                <ul className="space-y-1">
                  {analysis.ats_issues.map((issue) => (
                    <li key={issue} className="text-[13.5px] text-[var(--dim)]">
                      {issue}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </section>
      )}

      {/* Against a specific job */}
      {resume && (
        <section>
          <div className="mx-auto max-w-[1180px] px-6 py-12">
            <h2 className="display text-[24px]">Against a specific job</h2>
            <p className="mt-2 max-w-[58ch] text-[14px] leading-relaxed text-[var(--dim)]">
              Paste the requirements. Skills are matched deterministically against a vocabulary
              rather than guessed by a model, so the gap list is reproducible.
            </p>

            <div className="mt-6 grid gap-6 lg:grid-cols-2">
              <div>
                <textarea
                  value={jd}
                  onChange={(e) => setJd(e.target.value)}
                  placeholder="Paste the job description here…"
                  rows={11}
                  className="w-full resize-y rounded-[7px] border border-[var(--hairline)] bg-[var(--panel)] px-4 py-3.5 text-[13.5px] leading-relaxed text-[var(--text)] placeholder:text-[var(--dim)]"
                />
                <div className="mt-3 flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => void runMatch()}
                    disabled={matching || jd.trim().length < 50}
                    className="inline-flex items-center gap-2 rounded-[6px] px-4 py-2.5 text-[13.5px] font-medium transition-opacity disabled:opacity-40"
                    style={{ background: 'var(--signal)', color: '#04211D' }}
                  >
                    {matching && <Loader2 size={15} className="animate-spin" />}
                    Compare
                  </button>
                  <span className="text-[12px] text-[var(--dim)]">
                    {jd.trim().length < 50
                      ? `${50 - jd.trim().length} more characters`
                      : `${jd.trim().length} characters`}
                  </span>
                </div>
              </div>

              <div className="panel rounded-[7px] px-5 py-5">
                {!match ? (
                  <p className="text-[13.5px] text-[var(--dim)]">
                    The comparison appears here: which of the skills this job names your resume
                    already has, and which it does not.
                  </p>
                ) : (
                  <>
                    <div className="mb-5 flex items-baseline gap-3">
                      <span className="readout display text-[38px]" style={{ color: 'var(--signal)' }}>
                        {match.match_percentage}%
                      </span>
                      <span className="text-[13px] text-[var(--dim)]">of the named skills covered</span>
                    </div>

                    {match.matched_skills.length > 0 && (
                      <div className="mb-4">
                        <p className="mb-2 text-[12.5px] text-[var(--dim)]">In your resume</p>
                        <div className="flex flex-wrap gap-1.5">
                          {match.matched_skills.map((s) => (
                            <SkillChip key={s} name={s} state="have" />
                          ))}
                        </div>
                      </div>
                    )}

                    {match.missing_skills.length > 0 && (
                      <div className="mb-4">
                        <p className="mb-2 text-[12.5px] text-[var(--dim)]">Asked for, not found</p>
                        <div className="flex flex-wrap gap-1.5">
                          {match.missing_skills.map((s) => (
                            <SkillChip key={s} name={s} state="missing" />
                          ))}
                        </div>
                      </div>
                    )}

                    <ul className="mt-5 space-y-2 border-t border-[var(--hairline)] pt-4">
                      {match.recommendations.map((r, i) => (
                        <li key={i} className="text-[13.5px] leading-relaxed text-[var(--dim)]">
                          {r}
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

function Column({
  title,
  items,
  tone,
  empty,
}: {
  title: string;
  items: string[];
  tone: string;
  empty: string;
}) {
  return (
    <div>
      <p className="mb-3 text-[13px]" style={{ color: tone }}>
        {title}
      </p>
      {items.length === 0 ? (
        <p className="text-[13.5px] text-[var(--dim)]">{empty}</p>
      ) : (
        <ul className="space-y-2.5">
          {items.map((item) => (
            <li key={item} className="text-[13.5px] leading-relaxed text-[var(--dim)]">
              {item}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
