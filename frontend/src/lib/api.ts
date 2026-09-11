const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8020/api/v1';

const TOKEN_KEY = 'ara.token';

export function getToken(): string | null {
  try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
}
export function setToken(t: string) {
  try { localStorage.setItem(TOKEN_KEY, t); } catch { /* private mode */ }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (token) headers.set('Authorization', `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || body.error || `${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export interface ResumeMeta {
  id: string;
  filename: string;
  content_type: string;
  text_length: number;
  created_at: string;
}

export interface ScoreBreakdown {
  structure: number;
  skills: number;
  experience: number;
  education: number;
  projects: number;
  ats: number;
}

export interface Analysis {
  overall_score: number;
  breakdown: ScoreBreakdown;
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
  ats_issues: string[];
  detected_skills: string[];
}

export interface JobMatch {
  match_percentage: number;
  matched_skills: string[];
  missing_skills: string[];
  recommendations: string[];
}

export const api = {
  register: (email: string, password: string, full_name: string) =>
    request<{ id: string }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, full_name }),
    }),

  login: (email: string, password: string) =>
    request<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  uploadResume: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<{ message: string; resume: ResumeMeta }>('/resumes/upload', {
      method: 'POST',
      body: form,
    });
  },

  listResumes: () => request<ResumeMeta[]>('/resumes'),

  analyze: (resumeId: string) => request<Analysis>(`/analysis/resume/${resumeId}`),

  match: (resumeId: string, jobDescription: string) =>
    request<JobMatch>(`/matching/resume/${resumeId}`, {
      method: 'POST',
      body: JSON.stringify({ job_description: jobDescription }),
    }),
};
