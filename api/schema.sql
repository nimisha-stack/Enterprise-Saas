-- ============================================================================
-- AI Recruitment Agent — PostgreSQL schema (Postgres 15+ with pgvector)
-- Multi-tenant. One database, organization_id scoping on every business table.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS vector;        -- pgvector for semantic resume search
CREATE EXTENSION IF NOT EXISTS pg_trgm;       -- fuzzy text search on names/skills

-- ---------------------------------------------------------------------------
-- Enums
-- ---------------------------------------------------------------------------
CREATE TYPE user_role        AS ENUM ('admin', 'recruiter', 'hiring_manager');
CREATE TYPE job_status        AS ENUM ('draft', 'open', 'on_hold', 'closed');
CREATE TYPE ai_decision       AS ENUM ('auto_shortlist', 'recruiter_review', 'reject');
CREATE TYPE app_stage         AS ENUM (
    'applied', 'screened', 'shortlisted', 'interview_scheduled',
    'interview_completed', 'offer', 'joined', 'rejected', 'withdrawn'
);
CREATE TYPE comm_type         AS ENUM (
    'application_received', 'shortlisted', 'interview_invite', 'reminder',
    'interview_confirmation', 'offer', 'rejection', 'custom'
);
CREATE TYPE comm_status       AS ENUM ('queued', 'sent', 'failed', 'opened', 'replied');
CREATE TYPE interview_status  AS ENUM ('proposed', 'confirmed', 'completed', 'cancelled', 'no_show');

-- ---------------------------------------------------------------------------
-- Tenancy & people
-- ---------------------------------------------------------------------------
CREATE TABLE organizations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            TEXT NOT NULL,
    slug            TEXT UNIQUE NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email           TEXT NOT NULL,
    full_name       TEXT NOT NULL,
    role            user_role NOT NULL DEFAULT 'recruiter',
    oauth_subject   TEXT,                      -- maps to IdP subject (OAuth)
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, email)
);

-- ---------------------------------------------------------------------------
-- Jobs (hiring requirements) + structured parameters from the JD
-- ---------------------------------------------------------------------------
CREATE TABLE jobs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    created_by          UUID REFERENCES users(id),
    hiring_manager_id   UUID REFERENCES users(id),
    title               TEXT NOT NULL,
    company_name        TEXT NOT NULL,
    jd_raw              TEXT,                  -- pasted / uploaded JD
    jd_file_url         TEXT,                  -- attachment for shortlist emails
    status              job_status NOT NULL DEFAULT 'draft',

    -- structured hiring parameters (AI-derived, recruiter-editable)
    mandatory_skills    TEXT[] NOT NULL DEFAULT '{}',
    preferred_skills    TEXT[] NOT NULL DEFAULT '{}',
    min_experience      NUMERIC(4,1),          -- years
    max_experience      NUMERIC(4,1),
    education_req        TEXT,
    budget_min          NUMERIC(12,2),
    budget_max          NUMERIC(12,2),
    locations           TEXT[] NOT NULL DEFAULT '{}',
    max_notice_days     INT,
    rejection_criteria  TEXT[],                -- hard knock-outs

    -- optional per-job weight override (else org default is used)
    scoring_weights_id  UUID,
    jd_embedding        vector(1536),          -- for similar-role / similar-candidate search

    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_jobs_org_status ON jobs(organization_id, status);

-- ---------------------------------------------------------------------------
-- Candidates + extracted resume intelligence
-- ---------------------------------------------------------------------------
CREATE TABLE candidates (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    ats_external_id     TEXT,                  -- id in the source ATS
    full_name           TEXT NOT NULL,
    email               TEXT,
    phone               TEXT,
    current_company     TEXT,
    current_location    TEXT,
    resume_file_url     TEXT,
    resume_text         TEXT,                  -- parsed plain text
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, ats_external_id)
);
CREATE INDEX idx_candidates_name_trgm ON candidates USING gin (full_name gin_trgm_ops);

-- One row per candidate: the structured signal extracted from the resume.
CREATE TABLE resume_intelligence (
    candidate_id        UUID PRIMARY KEY REFERENCES candidates(id) ON DELETE CASCADE,
    skills              TEXT[] NOT NULL DEFAULT '{}',
    total_experience    NUMERIC(4,1),
    relevant_experience NUMERIC(4,1),
    domain              TEXT,
    industry            TEXT,
    education           JSONB,                 -- [{degree, field, institution, year}]
    certifications      TEXT[] DEFAULT '{}',
    projects            JSONB,                 -- [{name, summary, tech[]}]
    leadership_signal   TEXT,                  -- e.g. "led team of 6"
    career_growth       TEXT,                  -- trajectory summary
    notice_period_days  INT,
    previous_companies  TEXT[] DEFAULT '{}',
    employment_gaps     JSONB,                 -- [{from, to, months}]
    job_stability       TEXT,                  -- e.g. "avg tenure 2.3y"
    ats_keyword_match   NUMERIC(5,2),          -- % keyword overlap vs JD
    embedding           vector(1536),          -- semantic resume vector
    extracted_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_resume_embedding ON resume_intelligence
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- ---------------------------------------------------------------------------
-- Applications (candidate <-> job) + AI verdict
-- ---------------------------------------------------------------------------
CREATE TABLE applications (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    job_id              UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id        UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    stage               app_stage NOT NULL DEFAULT 'applied',

    -- AI verdict
    fit_score           NUMERIC(5,2),          -- 0..100
    ai_decision         ai_decision,
    ai_summary          TEXT,
    strengths           TEXT[],
    weaknesses          TEXT[],
    reasons             TEXT[],                -- why this decision
    recommendation      TEXT,                  -- hiring recommendation sentence

    -- recruiter override (recruiter is always in control)
    recruiter_override  ai_decision,
    overridden_by       UUID REFERENCES users(id),
    overridden_at       TIMESTAMPTZ,
    override_note       TEXT,

    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (job_id, candidate_id)
);
CREATE INDEX idx_apps_job_stage  ON applications(job_id, stage);
CREATE INDEX idx_apps_score      ON applications(job_id, fit_score DESC);

-- Per-component score breakdown (the weighted engine output, persisted for audit)
CREATE TABLE score_breakdown (
    application_id      UUID PRIMARY KEY REFERENCES applications(id) ON DELETE CASCADE,
    technical_skills    NUMERIC(5,2),
    relevant_experience NUMERIC(5,2),
    domain_fit          NUMERIC(5,2),
    education           NUMERIC(5,2),
    career_stability    NUMERIC(5,2),
    leadership          NUMERIC(5,2),
    communication       NUMERIC(5,2),
    location_notice     NUMERIC(5,2),
    mandatory_matched   BOOLEAN NOT NULL,
    missing_mandatory   TEXT[],
    weights_snapshot    JSONB                  -- weights used at scoring time
);

-- ---------------------------------------------------------------------------
-- Configurable scoring weights (admin-managed)
-- ---------------------------------------------------------------------------
CREATE TABLE scoring_weights (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name                TEXT NOT NULL DEFAULT 'default',
    technical_skills    NUMERIC(4,1) NOT NULL DEFAULT 30,
    relevant_experience NUMERIC(4,1) NOT NULL DEFAULT 20,
    domain_fit          NUMERIC(4,1) NOT NULL DEFAULT 15,
    education           NUMERIC(4,1) NOT NULL DEFAULT 10,
    career_stability    NUMERIC(4,1) NOT NULL DEFAULT 10,
    leadership          NUMERIC(4,1) NOT NULL DEFAULT 5,
    communication       NUMERIC(4,1) NOT NULL DEFAULT 5,
    location_notice     NUMERIC(4,1) NOT NULL DEFAULT 5,
    shortlist_threshold NUMERIC(4,1) NOT NULL DEFAULT 85,
    review_threshold    NUMERIC(4,1) NOT NULL DEFAULT 70,
    is_default          BOOLEAN NOT NULL DEFAULT true,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- Timeline (every action timestamped)
-- ---------------------------------------------------------------------------
CREATE TABLE timeline_events (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    application_id      UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    event_type          TEXT NOT NULL,         -- 'applied','screened','shortlisted',...
    actor_type          TEXT NOT NULL,         -- 'ai' | 'recruiter' | 'candidate' | 'system'
    actor_id            UUID,
    detail              JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_timeline_app ON timeline_events(application_id, created_at);

-- ---------------------------------------------------------------------------
-- Communication: editable templates + sent log
-- ---------------------------------------------------------------------------
CREATE TABLE email_templates (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    type                comm_type NOT NULL,
    subject             TEXT NOT NULL,
    body_html           TEXT NOT NULL,         -- supports {{handlebars}} vars
    is_active           BOOLEAN NOT NULL DEFAULT true,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, type, is_active)
);

CREATE TABLE communications (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    application_id      UUID REFERENCES applications(id) ON DELETE CASCADE,
    type                comm_type NOT NULL,
    to_email            TEXT NOT NULL,
    subject             TEXT NOT NULL,
    body_html           TEXT NOT NULL,
    status              comm_status NOT NULL DEFAULT 'queued',
    provider_message_id TEXT,
    reminder_due_at     TIMESTAMPTZ,           -- set for follow-up (2 business days)
    sent_at             TIMESTAMPTZ,
    replied_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_comms_reminder ON communications(reminder_due_at)
    WHERE status = 'sent' AND replied_at IS NULL;

-- ---------------------------------------------------------------------------
-- Interviews & availability
-- ---------------------------------------------------------------------------
CREATE TABLE interview_slots (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id      UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    proposed_by         TEXT NOT NULL,         -- 'candidate' | 'recruiter' | 'hiring_manager'
    starts_at           TIMESTAMPTZ NOT NULL,
    ends_at             TIMESTAMPTZ NOT NULL,
    is_selected         BOOLEAN NOT NULL DEFAULT false
);

CREATE TABLE interviews (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    application_id      UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    interviewer_id      UUID REFERENCES users(id),
    scheduled_at        TIMESTAMPTZ,
    duration_minutes    INT DEFAULT 45,
    location_or_link    TEXT,
    status              interview_status NOT NULL DEFAULT 'proposed',
    questions           JSONB,                 -- AI-generated question set
    feedback            JSONB,                 -- uploaded back to ATS
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- ATS integrations (modular connectors)
-- ---------------------------------------------------------------------------
CREATE TABLE ats_integrations (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    provider            TEXT NOT NULL,         -- 'greenhouse','lever','workable','freshteam','custom'
    credentials         JSONB NOT NULL,        -- encrypted at rest (api keys / oauth tokens)
    is_active           BOOLEAN NOT NULL DEFAULT true,
    last_synced_at      TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- Audit log for AI decisions + automation toggles
-- ---------------------------------------------------------------------------
CREATE TABLE ai_audit_log (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    application_id      UUID REFERENCES applications(id) ON DELETE SET NULL,
    action              TEXT NOT NULL,         -- 'score','decision','email_draft','schedule'
    model               TEXT,
    prompt_version      TEXT,
    input_digest        TEXT,                  -- hash of inputs (no PII in clear)
    output              JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE automation_settings (
    organization_id     UUID PRIMARY KEY REFERENCES organizations(id) ON DELETE CASCADE,
    auto_shortlist_email    BOOLEAN NOT NULL DEFAULT true,
    auto_rejection_email    BOOLEAN NOT NULL DEFAULT false,  -- off by default; human review
    auto_reminders          BOOLEAN NOT NULL DEFAULT true,
    auto_schedule           BOOLEAN NOT NULL DEFAULT false,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE recruiter_notes (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    application_id      UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    author_id           UUID REFERENCES users(id),
    body                TEXT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_notes_app ON recruiter_notes(application_id, created_at DESC);

CREATE TABLE notifications (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title               TEXT NOT NULL,
    body                TEXT,
    link                TEXT,
    is_read             BOOLEAN NOT NULL DEFAULT false,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_notif_user_unread ON notifications(user_id) WHERE is_read = false;
