# AI Resume Analyzer — how it works

A walkthrough in the order a request travels. If you are reading this before an
interview, the four headings below are the four things worth being able to explain.

---

## 1. The problem

Applicant tracking systems parse a resume, score it, and reject it without ever
saying why. The candidate gets no signal, so the next application repeats the
same mistakes.

This reads the same document the same way and shows the result: section by
section, and against a specific job description.

## 2. The request path

```
Browser (React + Vite)
  │  frontend/src/lib/api.ts        one fetch wrapper, attaches the bearer token
  ▼
app/main.py                         CORS, request logging, error handlers
  │
  ▼
app/core/dependencies.py            resolves the JWT to a user
  │
  ▼
app/api/v1/endpoints/<area>.py      HTTP only: validate, call a service, shape a response
  │
  ├─ app/cache/service.py           cache-aside on Redis, degrades to a miss
  │
  ▼
app/services/<area>_service.py      the logic worth testing
  │     └─ app/utils/skills.py      deterministic skill extraction
  ▼
app/models/                         Motor / MongoDB documents
```

Endpoints hold no logic. Services hold no HTTP. That split is why the test
suite can cover the interesting parts without spinning up a server.

## 3. The three decisions worth defending

### Skill extraction is deterministic, not model-generated

`app/utils/skills.py` holds an 80-entry vocabulary of canonical skills with
aliases, matched on word boundaries that survive the symbols real skill names
contain — `c++`, `c#`, `node.js`. A plain `\b` breaks after `+` and `#`, so the
boundaries are lookarounds.

The output is a claim about the candidate's own document, so it has to be
reproducible and explainable. A model is free to comment on top; it is never the
source of the skill list. This also makes the gap list testable, which a
generated list would not be.

### The score is coverage of the job, not document similarity

`MatchingService` previously used Jaccard similarity over every token in both
documents. Two problems: the union included every resume-only word, so a longer
resume scored worse for no reason; and it could not say *which* skills were
missing, which is the only part a candidate can act on.

The score is now: of the skills the job description names, how many appear in
the resume. `tests/test_matching_service.py` pins this, including a test that a
padded resume scores identically.

### A cache outage must not be an outage

`CacheService` wrapped Redis and let `RedisError` propagate, so with Redis down
the analysis endpoint returned 500 rather than recomputing — a cache took down
the feature it existed to speed up. Reads now degrade to a miss and writes to a
no-op, logged once per process.

## 4. Where to look first

| Question | File |
|---|---|
| How are skills recognised? | `app/utils/skills.py` |
| How is the match scored? | `app/services/matching_service.py` |
| What does the score break down into? | `app/services/analysis_service.py` |
| How does auth work? | `app/core/security.py` |
| How does the UI call the API? | `frontend/src/lib/api.ts` |
| How is the 3D hero built? | `frontend/src/components/ScanStage.tsx` |

## Bugs this codebase had, and what they taught

| Bug | Cause | Fix |
|---|---|---|
| Nobody could register | passlib 1.7.4 reads `bcrypt.__about__`, removed in bcrypt 4.1; the failure surfaced as a bogus "longer than 72 bytes" error for an 8-character password | Dropped passlib, used bcrypt directly, and reject over-length passwords instead of letting bcrypt silently truncate at 72 bytes |
| Analysis returned 500 | Redis unreachable, and the cache raised rather than degraded | Cache-aside now tolerates an outage |
| Any site could call the API | `allow_origins=["*"]` with `allow_credentials=True` — a combination browsers reject outright | Origins come from config; credentials off, since auth is a header not a cookie |
| Missing-skills list was always empty | The endpoint returned hardcoded `[]` | Implemented the vocabulary and the gap calculation |

## Known gaps

- Scoring is heuristic: section presence plus formatting checks. It does not judge writing quality.
- The vocabulary is hand-maintained. It will miss a skill it has never seen, which is a false negative on the resume and on the job description equally.
- The LLM career-chat endpoint needs `OPENAI_API_KEY`; everything above works without one.
