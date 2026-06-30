import { Application, CandidateDetail, DashboardData, Note, TimelineEvent } from "./types";
import { mockCandidate, mockDashboard, mockNotes, mockTimeline } from "./mock";

const BASE = process.env.NEXT_PUBLIC_API_BASE || "/api";
const TOKEN = process.env.NEXT_PUBLIC_DEV_TOKEN || "";

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  if (!BASE) throw new Error("no-backend");
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${TOKEN}`,
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json() as Promise<T>;
}

/** Each call tries the live backend, then falls back to mock data so the UI
 *  is always runnable. The fallback is silent by design for local/demo use. */
async function withFallback<T>(live: () => Promise<T>, fallback: T): Promise<T> {
  try {
    return await live();
  } catch {
    return fallback;
  }
}

export function getDashboard(): Promise<DashboardData> {
  return withFallback(() => api<DashboardData>("/dashboard"), mockDashboard);
}

export function getApplications(jobId: string): Promise<{ applications: Application[] }> {
  return withFallback(
    () => api<{ applications: Application[] }>(`/jobs/${jobId}/applications`),
    { applications: mockDashboard.ai_recommendations.map((r) => ({
        id: r.application_id, candidate_name: r.name, fit_score: r.score,
        ai_decision: r.decision, stage: "screened" as const,
    })) },
  );
}

export function getCandidate(applicationId: string): Promise<CandidateDetail> {
  return withFallback(
    () => api<CandidateDetail>(`/applications/${applicationId}/detail`),
    mockCandidate,
  );
}

export function getTimeline(applicationId: string): Promise<TimelineEvent[]> {
  return withFallback(
    () => api<TimelineEvent[]>(`/applications/${applicationId}/timeline`),
    mockTimeline,
  );
}

export function getNotes(applicationId: string): Promise<Note[]> {
  return withFallback(
    () => api<Note[]>(`/applications/${applicationId}/notes`),
    mockNotes,
  );
}

export function overrideDecision(applicationId: string, decision: string, note?: string) {
  return api(`/applications/${applicationId}/override`, {
    method: "POST",
    body: JSON.stringify({ decision, note }),
  });
}

export function askCopilot(jobId: string, question: string) {
  return withFallback(
    () => api<{ understood: string; results: Application[] }>(`/jobs/${jobId}/copilot`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
    {
      understood: `Interpreted: "${question}"`,
      results: mockDashboard.ai_recommendations.map((r) => ({
        id: r.application_id, candidate_name: r.name, fit_score: r.score,
        ai_decision: r.decision, stage: "screened" as const,
      })),
    },
  );
}

import {
  Analytics, InterviewItem, JobDetail, JobSummary, ParsedParams, SchedulableCandidate,
} from "./types";
import {
  mockAnalytics, mockInterviews, mockJobDetail, mockJobs, mockParsed, mockSchedulable,
} from "./mock";

export function getJobs(): Promise<JobSummary[]> {
  return withFallback(() => api<JobSummary[]>("/jobs"), mockJobs);
}

export function getJob(id: string): Promise<JobDetail> {
  return withFallback(() => api<JobDetail>(`/jobs/${id}`), { ...mockJobDetail, id });
}

export function parseJD(jd: string): Promise<ParsedParams> {
  return withFallback(
    () => api<{ parsed_params: ParsedParams }>("/jobs/parse", {
      method: "POST", body: JSON.stringify({ jd_text: jd }),
    }).then((r) => r.parsed_params),
    mockParsed,
  );
}

export function createJob(body: {
  title: string; company_name: string; jd_text: string;
}): Promise<{ id: string }> {
  return withFallback(
    () => api<{ id: string }>("/jobs", { method: "POST", body: JSON.stringify(body) }),
    { id: "j-new" },
  );
}

export function startScreening(jobId: string) {
  return api(`/jobs/${jobId}/screen`, { method: "POST" });
}

export function getInterviews(): Promise<InterviewItem[]> {
  return withFallback(() => api<InterviewItem[]>("/interviews"), mockInterviews);
}

export function getSchedulable(): Promise<SchedulableCandidate[]> {
  return withFallback(() => api<SchedulableCandidate[]>("/interviews/schedulable"), mockSchedulable);
}

export function bookInterview(applicationId: string, body: {
  interviewer_id: string; interviewer_windows: { start: string; end: string }[];
}) {
  return api(`/applications/${applicationId}/schedule`, {
    method: "POST", body: JSON.stringify({ ...body, duration_minutes: 45 }),
  });
}

export function getAnalytics(): Promise<Analytics> {
  return withFallback(() => api<Analytics>("/analytics"), mockAnalytics);
}

// ---- Phase 5: admin ----
export interface AdminUser { id: string; email: string; full_name: string; role: string; is_active: boolean; }
export interface WeightsT {
  technical_skills: number; relevant_experience: number; domain_fit: number; education: number;
  career_stability: number; leadership: number; communication: number; location_notice: number;
  shortlist_threshold: number; review_threshold: number;
}
export interface AutomationsT {
  auto_shortlist_email: boolean; auto_rejection_email: boolean; auto_reminders: boolean; auto_schedule: boolean;
}

const mockUsers: AdminUser[] = [
  { id: "u1", email: "pankaj.rai@fieldassist.com", full_name: "Pankaj Rai", role: "admin", is_active: true },
  { id: "u2", email: "r.khan@fieldassist.com", full_name: "Rana Khan", role: "recruiter", is_active: true },
  { id: "u3", email: "u.singh@fieldassist.com", full_name: "Uday Singh", role: "hiring_manager", is_active: true },
  { id: "u4", email: "d.bisht@fieldassist.com", full_name: "Diksha Bisht", role: "recruiter", is_active: false },
];
const mockWeights: WeightsT = {
  technical_skills: 30, relevant_experience: 20, domain_fit: 15, education: 10,
  career_stability: 10, leadership: 5, communication: 5, location_notice: 5,
  shortlist_threshold: 85, review_threshold: 70,
};
const mockAutomations: AutomationsT = {
  auto_shortlist_email: true, auto_rejection_email: false, auto_reminders: true, auto_schedule: false,
};
const mockIntegrations = [{ id: "i1", provider: "freshteam", is_active: true, last_synced_at: "2026-06-30T04:00:00Z" }];
const mockAudit = [
  { action: "score", model: "claude-sonnet-4-6", prompt_version: "2026-06-29.v1", created_at: "2026-06-30T03:58:00Z" },
  { action: "decision", model: "claude-sonnet-4-6", prompt_version: "2026-06-29.v1", created_at: "2026-06-30T03:58:01Z" },
  { action: "email_draft", model: "claude-sonnet-4-6", prompt_version: "2026-06-29.v1", created_at: "2026-06-30T03:58:02Z" },
];

export const getAdminUsers = () => withFallback(() => api<AdminUser[]>("/admin/users"), mockUsers);
export const getWeights = () => withFallback(() => api<WeightsT>("/admin/weights"), mockWeights);
export const saveWeights = (w: WeightsT) => api("/admin/weights", { method: "PUT", body: JSON.stringify(w) });
export const getAutomations = () => withFallback(() => api<AutomationsT>("/admin/automations"), mockAutomations);
export const saveAutomations = (a: AutomationsT) => api("/admin/automations", { method: "PUT", body: JSON.stringify(a) });
export const getIntegrations = () => withFallback(() => api<typeof mockIntegrations>("/admin/integrations"), mockIntegrations);
export const getAudit = () => withFallback(() => api<typeof mockAudit>("/admin/audit"), mockAudit);
