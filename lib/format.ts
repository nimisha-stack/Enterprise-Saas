import { Decision } from "./types";

export const decisionMeta: Record<Decision, { label: string; cls: string; band: string }> = {
  auto_shortlist:   { label: "Shortlist", cls: "text-shortlist bg-shortlist-bg", band: "var(--shortlist)" },
  recruiter_review: { label: "Review",    cls: "text-review bg-review-bg",       band: "var(--review)" },
  reject:           { label: "Reject",    cls: "text-reject bg-reject-bg",       band: "var(--reject)" },
};

export function scoreBand(score: number): Decision {
  if (score > 85) return "auto_shortlist";
  if (score >= 70) return "recruiter_review";
  return "reject";
}

export function scoreColor(score: number): string {
  return decisionMeta[scoreBand(score)].band;
}

export const componentLabels: Record<string, string> = {
  technical_skills: "Technical skills",
  relevant_experience: "Relevant experience",
  domain_fit: "Domain fit",
  education: "Education",
  career_stability: "Career stability",
  leadership: "Leadership",
  communication: "Communication",
  location_notice: "Location & notice",
};

export const componentWeights: Record<string, number> = {
  technical_skills: 30, relevant_experience: 20, domain_fit: 15, education: 10,
  career_stability: 10, leadership: 5, communication: 5, location_notice: 5,
};
