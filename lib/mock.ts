import { CandidateDetail, DashboardData, Note, TimelineEvent } from "./types";

export const mockDashboard: DashboardData = {
  metrics: {
    pending_screenings: 23,
    awaiting_response: 8,
    todays_interviews: 4,
    open_roles: 6,
    avg_time_to_screen_hrs: 1.4,
    shortlist_rate: 0.18,
  },
  funnel: [
    { stage: "Applied", count: 312 },
    { stage: "Screened", count: 187 },
    { stage: "Shortlisted", count: 41 },
    { stage: "Interview", count: 22 },
    { stage: "Offer", count: 6 },
    { stage: "Joined", count: 3 },
  ],
  ai_recommendations: [
    { application_id: "a1", name: "Aarav Mehta", role: "Senior Backend Engineer", score: 94, decision: "auto_shortlist" },
    { application_id: "a2", name: "Diya Sharma", role: "Senior Backend Engineer", score: 89, decision: "auto_shortlist" },
    { application_id: "a3", name: "Kabir Nair", role: "Product Designer", score: 81, decision: "recruiter_review" },
    { application_id: "a4", name: "Ishaan Rao", role: "Data Analyst", score: 78, decision: "recruiter_review" },
  ],
  today_interviews: [
    { time: "11:00", name: "Meera Iyer", role: "Frontend Engineer", interviewer: "R. Khan" },
    { time: "13:30", name: "Vivaan Bose", role: "Backend Engineer", interviewer: "U. Singh" },
    { time: "15:00", name: "Anaya Gupta", role: "Product Designer", interviewer: "D. Bisht" },
    { time: "16:30", name: "Reyansh Jain", role: "Data Analyst", interviewer: "P. Rai" },
  ],
  awaiting_response: [
    { name: "Sara Khan", role: "Backend Engineer", sent_days_ago: 1 },
    { name: "Arjun Verma", role: "Product Designer", sent_days_ago: 2 },
    { name: "Nisha Pillai", role: "Data Analyst", sent_days_ago: 3 },
  ],
  recent_activity: [
    { actor: "AI", action: "shortlisted", subject: "Aarav Mehta", when: "12m ago" },
    { actor: "AI", action: "sent invite to", subject: "Diya Sharma", when: "26m ago" },
    { actor: "P. Rai", action: "overrode → review", subject: "Kabir Nair", when: "1h ago" },
    { actor: "AI", action: "screened 18 candidates for", subject: "Backend Engineer", when: "2h ago" },
    { actor: "AI", action: "rejected", subject: "11 candidates (missing mandatory)", when: "2h ago" },
  ],
  notifications: [
    { id: "n1", title: "3 candidates replied with availability", when: "20m ago" },
    { id: "n2", title: "Screening finished: Product Designer (52 candidates)", when: "1h ago" },
    { id: "n3", title: "Reminder sent to 2 candidates", when: "3h ago" },
  ],
};

export const mockCandidate: CandidateDetail = {
  id: "c1",
  application_id: "a1",
  full_name: "Aarav Mehta",
  email: "aarav.mehta@example.com",
  current_company: "Razorpay",
  current_location: "Gurugram",
  job_title: "Senior Backend Engineer",
  company_name: "FieldAssist",
  fit_score: 94,
  ai_decision: "auto_shortlist",
  effective_decision: "auto_shortlist",
  recommendation: "Strong fit. Auto-shortlist and request interview availability.",
  strengths: ["Technical Skills", "Relevant Experience", "Domain Fit", "Career Stability"],
  weaknesses: [],
  missing_mandatory: [],
  breakdown: {
    technical_skills: 96,
    relevant_experience: 100,
    domain_fit: 100,
    education: 100,
    career_stability: 92,
    leadership: 90,
    communication: 85,
    location_notice: 100,
  },
  notice_period_days: 30,
  relevant_experience: 6,
  resume_text:
    "AARAV MEHTA\nSenior Backend Engineer · Gurugram\n\nSUMMARY\n6 years building B2B SaaS backend services. " +
    "Led a team of 5 engineers at Razorpay. Specialised in Python, FastAPI, and PostgreSQL at scale.\n\n" +
    "EXPERIENCE\nRazorpay — Senior Backend Engineer (2021–present)\n" +
    "• Owned payments reconciliation service handling 4M+ daily transactions.\n" +
    "• Migrated monolith modules to FastAPI microservices; cut p95 latency 38%.\n" +
    "• Mentored 5 engineers; introduced code-review SLAs.\n\n" +
    "Paytm — Backend Engineer (2018–2021)\n" +
    "• Built merchant onboarding APIs in Python/Django.\n\n" +
    "SKILLS\nPython, FastAPI, PostgreSQL, React, Docker, AWS, Redis, Kafka\n\n" +
    "EDUCATION\nB.Tech, Computer Science — IIT Delhi (2018)",
};

export const mockTimeline: TimelineEvent[] = [
  { id: "t1", event_type: "applied", actor_type: "candidate", created_at: "2026-06-25T09:12:00Z" },
  { id: "t2", event_type: "screened", actor_type: "ai", detail: { score: 94, decision: "auto_shortlist" }, created_at: "2026-06-25T09:14:00Z" },
  { id: "t3", event_type: "shortlisted", actor_type: "ai", created_at: "2026-06-25T09:14:05Z" },
  { id: "t4", event_type: "email_shortlisted", actor_type: "ai", created_at: "2026-06-25T09:14:10Z" },
  { id: "t5", event_type: "availability_submitted", actor_type: "candidate", created_at: "2026-06-26T14:02:00Z" },
];

export const mockNotes: Note[] = [
  { id: "no1", author: "P. Rai", body: "Phone screen went well — confident communicator, strong on system design.", created_at: "2026-06-26T15:30:00Z" },
];

import { Analytics, InterviewItem, JobDetail, JobSummary, ParsedParams, SchedulableCandidate } from "./types";

export const mockJobs: JobSummary[] = [
  { id: "j1", title: "Senior Backend Engineer", company_name: "FieldAssist", status: "open", candidates: 84, shortlisted: 11, awaiting: 4, opened_days_ago: 6 },
  { id: "j2", title: "Product Designer", company_name: "FieldAssist", status: "open", candidates: 52, shortlisted: 7, awaiting: 2, opened_days_ago: 9 },
  { id: "j3", title: "Data Analyst", company_name: "FieldAssist", status: "open", candidates: 63, shortlisted: 9, awaiting: 2, opened_days_ago: 4 },
  { id: "j4", title: "Engineering Manager", company_name: "FieldAssist", status: "on_hold", candidates: 21, shortlisted: 3, awaiting: 0, opened_days_ago: 14 },
];

export const mockJobDetail: JobDetail = {
  ...mockJobs[0],
  jd_text: "We're hiring a Senior Backend Engineer to own our B2B SaaS platform services...",
  mandatory_skills: ["Python", "FastAPI", "PostgreSQL"],
  preferred_skills: ["React", "AWS", "Docker", "Redis"],
  min_experience: 4,
  education_req: "Bachelor's in Computer Science",
  locations: ["Gurugram", "Remote"],
  max_notice_days: 45,
  budget_min: 2500000,
  budget_max: 4000000,
};

export const mockParsed: ParsedParams = {
  mandatory_skills: ["Python", "FastAPI", "PostgreSQL"],
  preferred_skills: ["React", "AWS", "Docker"],
  min_experience: 4,
  education_req: "Bachelor's in Computer Science",
  locations: ["Gurugram", "Remote"],
  max_notice_days: 45,
  budget_min: 2500000,
  budget_max: 4000000,
};

export const mockInterviews: InterviewItem[] = [
  { id: "iv1", application_id: "a1", candidate_name: "Meera Iyer", role: "Frontend Engineer", interviewer: "R. Khan", starts_at: "2026-06-30T11:00:00Z", status: "confirmed" },
  { id: "iv2", application_id: "a2", candidate_name: "Vivaan Bose", role: "Backend Engineer", interviewer: "U. Singh", starts_at: "2026-06-30T13:30:00Z", status: "confirmed" },
  { id: "iv3", application_id: "a3", candidate_name: "Anaya Gupta", role: "Product Designer", interviewer: "D. Bisht", starts_at: "2026-07-01T15:00:00Z", status: "proposed" },
];

export const mockSchedulable: SchedulableCandidate[] = [
  { application_id: "a1", candidate_name: "Aarav Mehta", role: "Senior Backend Engineer", slots: [
    { id: "s1", start: "2026-07-01T09:00:00Z", end: "2026-07-01T10:00:00Z" },
    { id: "s2", start: "2026-07-01T14:00:00Z", end: "2026-07-01T15:30:00Z" },
    { id: "s3", start: "2026-07-02T11:00:00Z", end: "2026-07-02T12:00:00Z" },
  ]},
  { application_id: "a2", candidate_name: "Diya Sharma", role: "Senior Backend Engineer", slots: [
    { id: "s4", start: "2026-07-01T16:00:00Z", end: "2026-07-01T17:00:00Z" },
    { id: "s5", start: "2026-07-03T10:00:00Z", end: "2026-07-03T11:00:00Z" },
  ]},
];

export const mockAnalytics: Analytics = {
  kpis: [
    { label: "Time to screen", value: "1.4h", delta: "-82%" },
    { label: "Shortlist rate", value: "18%", delta: "+3%" },
    { label: "Recruiter hours saved", value: "71%", delta: "" },
    { label: "Offer acceptance", value: "86%", delta: "+5%" },
  ],
  decision_mix: [
    { decision: "auto_shortlist", count: 41 },
    { decision: "recruiter_review", count: 96 },
    { decision: "reject", count: 175 },
  ],
  time_to_screen: [
    { day: "Mon", hours: 2.1 }, { day: "Tue", hours: 1.8 }, { day: "Wed", hours: 1.5 },
    { day: "Thu", hours: 1.6 }, { day: "Fri", hours: 1.2 }, { day: "Sat", hours: 1.0 }, { day: "Sun", hours: 1.4 },
  ],
  by_role: [
    { role: "Backend Engineer", screened: 84, shortlisted: 11 },
    { role: "Product Designer", screened: 52, shortlisted: 7 },
    { role: "Data Analyst", screened: 63, shortlisted: 9 },
    { role: "Eng Manager", screened: 21, shortlisted: 3 },
  ],
};
