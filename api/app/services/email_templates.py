"""
app/services/email_templates.py — Default templates (editable per org via the
email_templates table) + a small {{var}} renderer. Two modes:
  * template mode: fill a stored/default template (fast, deterministic, editable)
  * llm mode:      generate via the EMAIL_* prompts (dynamic, personalised)
Admins choose per type; we default to template mode for auditability.
"""
from __future__ import annotations
import re

# comm_type -> (subject, body_html). Mirrors the email_templates seed rows.
DEFAULT_TEMPLATES: dict[str, tuple[str, str]] = {
    "application_received": (
        "We received your application — {{job_title}}",
        "<p>Hi {{candidate_name}},</p><p>Thanks for applying for "
        "<strong>{{job_title}}</strong> at {{company_name}}. Our team is reviewing "
        "your profile and will be in touch.</p><p>Best,<br>{{company_name}} Talent Team</p>",
    ),
    "shortlisted": (
        "You've been shortlisted — {{job_title}} at {{company_name}}",
        "<p>Hi {{candidate_name}},</p><p>Great news — you've been shortlisted for "
        "<strong>{{job_title}}</strong> at {{company_name}}.</p>"
        "<p>{{role_details}}</p>"
        "<p>The job description is attached. To move forward, please reply with "
        "<strong>2–3 interview time slots</strong> that work for you over the next week.</p>"
        "<p>Next step: a {{duration}}-minute interview with the hiring team.</p>"
        "<p>Looking forward,<br>{{company_name}} Talent Team</p>",
    ),
    "interview_invite": (
        "Interview invitation — {{job_title}}",
        "<p>Hi {{candidate_name}},</p><p>We'd like to invite you to interview for "
        "<strong>{{job_title}}</strong>.</p><p>Please confirm one of the proposed "
        "times: {{slots}}.</p><p>Best,<br>{{company_name}} Talent Team</p>",
    ),
    "interview_confirmation": (
        "Interview confirmed — {{job_title}} on {{interview_time}}",
        "<p>Hi {{candidate_name}},</p><p>Your interview for <strong>{{job_title}}</strong> "
        "is confirmed for <strong>{{interview_time}}</strong>.</p>"
        "<p>Joining details: {{location_or_link}}</p><p>See you then,<br>"
        "{{company_name}} Talent Team</p>",
    ),
    "reminder": (
        "Following up — {{job_title}} interview availability",
        "<p>Hi {{candidate_name}},</p><p>Just following up on our note about the "
        "<strong>{{job_title}}</strong> role. When you have a moment, please share "
        "2–3 interview slots that suit you.</p><p>Warm regards,<br>"
        "{{company_name}} Talent Team</p>",
    ),
    "offer": (
        "Your offer — {{job_title}} at {{company_name}}",
        "<p>Hi {{candidate_name}},</p><p>We're delighted to extend an offer for "
        "<strong>{{job_title}}</strong>. A member of our team will reach out with "
        "details shortly.</p><p>Congratulations,<br>{{company_name}} Talent Team</p>",
    ),
    "rejection": (
        "Update on your application — {{job_title}}",
        "<p>Hi {{candidate_name}},</p><p>Thank you for your interest in "
        "<strong>{{job_title}}</strong> at {{company_name}} and for the time you "
        "invested. After careful review we won't be moving forward at this time. "
        "We'd genuinely welcome a future application.</p><p>Warm wishes,<br>"
        "{{company_name}} Talent Team</p>",
    ),
}

_VAR = re.compile(r"\{\{\s*(\w+)\s*\}\}")


def render(template: str, variables: dict) -> str:
    """Replace {{var}} with values; unknown vars become empty strings."""
    return _VAR.sub(lambda m: str(variables.get(m.group(1), "")), template)


def render_template(comm_type: str, variables: dict,
                    override: tuple[str, str] | None = None) -> tuple[str, str]:
    subject_tpl, body_tpl = override or DEFAULT_TEMPLATES[comm_type]
    return render(subject_tpl, variables), render(body_tpl, variables)


def render_via_llm(llm, comm_type: str, variables: dict) -> tuple[str, str]:
    """Dynamic generation using the EMAIL_* prompts (Phase 1)."""
    from app.core import prompts
    user_builders = {
        "shortlisted": lambda v: prompts.email_shortlist_user(
            v.get("candidate_name"), v.get("job_title"), v.get("company_name"),
            v.get("role_details", "")),
        "rejection": lambda v: prompts.email_reject_user(
            v.get("candidate_name"), v.get("job_title"), v.get("company_name")),
        "reminder": lambda v: prompts.email_reminder_user(
            v.get("candidate_name"), v.get("job_title"), v.get("company_name")),
    }
    builder = user_builders.get(comm_type)
    if not builder:                       # fall back to template for types w/o a prompt
        return render_template(comm_type, variables)
    out = llm.extract_json(prompts.EMAIL_SYSTEM, builder(variables))
    return out.get("subject", ""), out.get("body_html", "")
