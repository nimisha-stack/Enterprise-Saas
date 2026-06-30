export type Decision = "auto_shortlist" | "recruiter_review" | "reject";

export type Stage =
  | "applied" | "screened" | "shortlisted" | "interview_scheduled"
  | "interview_completed" | "offer" | "joined" | "rejected";

export interface ScoreBreakdown {
  technical_skills: number;
  relevant_experience: number;
  domain_fit: number;
  education: number;
  career_stability: number;
  leadership: number;
  communication: number;
  location_notice: number;
}

export interface Application {
  id: string;
  candidate_name: string;
  fit_score: number | null;
  ai_decision: Decision | null;
  effective?: Decision | null;
  stage: Stage;
  strengths?: string[];
  weaknesses?: string[];
}

export interface CandidateDetail {
  id: string;
  application_id: string;
  full_name: string;
  email?: string;
  current_company?: string;
  current_location?: string;
  job_title: string;
  company_name: string;
  fit_score: number;
  ai_decision: Decision;
  effective_decision: Decision;
  recommendation: string;
  strengths: string[];
  weaknesses: string[];
  missing_mandatory: string[];
  breakdown: ScoreBreakdown;
  resume_text: string;
  notice_period_days?: number;
  relevant_experience?: number;
}

export interface TimelineEvent {
  id: string;
  event_type: string;
  actor_type: "ai" | "recruiter" | "candidate" | "system";
  detail?: Record<string, unknown>;
  created_at: string;
}

export interface Note {
  id: string;
  author: string;
  body: string;
  created_at: string;
}

export interface DashboardData {
  metrics: {
    pending_screenings: number;
    awaiting_response: number;
    todays_interviews: number;
    open_roles: number;
    avg_time_to_screen_hrs: number;
    shortlist_rate: number;
  };
  funnel: { stage: string; count: number }[];
  ai_recommendations: { application_id: string; name: string; role: string; score: number; decision: Decision }[];
  today_interviews: { time: string; name: string; role: string; interviewer: string }[];
  awaiting_response: { name: string; role: string; sent_days_ago: number }[];
  recent_activity: { actor: string; action: string; subject: string; when: string }[];
  notifications: { id: string; title: string; when: string }[];
}

export interface JobSummary {
  id: string;
  title: string;
  company_name: string;
  status: "draft" | "open" | "on_hold" | "closed";
  candidates: number;
  shortlisted: number;
  awaiting: number;
  opened_days_ago: number;
}

export interface JobDetail extends JobSummary {
  jd_text: string;
  mandatory_skills: string[];
  preferred_skills: string[];
  min_experience: number | null;
  education_req: string | null;
  locations: string[];
  max_notice_days: number | null;
  budget_min: number | null;
  budget_max: number | null;
}

export interface ParsedParams {
  mandatory_skills: string[];
  preferred_skills: string[];
  min_experience: number | null;
  education_req: string | null;
  locations: string[];
  max_notice_days: number | null;
  budget_min: number | null;
  budget_max: number | null;
}

export interface InterviewItem {
  id: string;
  application_id: string;
  candidate_name: string;
  role: string;
  interviewer: string;
  starts_at: string;
  status: "confirmed" | "proposed" | "completed";
}

export interface SchedulableCandidate {
  application_id: string;
  candidate_name: string;
  role: string;
  slots: { id: string; start: string; end: string }[];
}

export interface Analytics {
  kpis: { label: string; value: string; delta?: string }[];
  decision_mix: { decision: Decision; count: number }[];
  time_to_screen: { day: string; hours: number }[];
  by_role: { role: string; screened: number; shortlisted: number }[];
}
