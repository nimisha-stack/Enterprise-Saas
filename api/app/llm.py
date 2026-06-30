"""
app/llm.py — LLM access behind a small protocol so business logic doesn't depend
on a vendor. ClaudeLLM calls the Anthropic API; StubLLM returns deterministic
extractions for tests/demo. Both return parsed JSON (dict).
"""
from __future__ import annotations
from typing import Protocol
import json
import re


class LLMClient(Protocol):
    def extract_json(self, system: str, user: str) -> dict: ...


def _parse_json(text: str) -> dict:
    """Strip accidental markdown fences and parse. Raises on invalid JSON."""
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    return json.loads(cleaned)


# ---------------------------------------------------------------------------
# Real Claude client
# ---------------------------------------------------------------------------
class ClaudeLLM:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6", max_tokens: int = 1500):
        import anthropic  # imported lazily so tests don't need the SDK
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model
        self._max_tokens = max_tokens

    def extract_json(self, system: str, user: str) -> dict:
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")
        return _parse_json(text)


# ---------------------------------------------------------------------------
# Offline stub — deterministic, no network. Heuristic resume parsing.
# ---------------------------------------------------------------------------
class StubLLM:
    """Good enough to exercise the full pipeline in tests. NOT for production."""

    def extract_json(self, system: str, user: str) -> dict:
        if "resume parser" in system.lower():
            return self._extract_resume(user)
        if "structured hiring parameters" in system.lower():
            return self._parse_jd(user)
        return {}

    def _extract_resume(self, user: str) -> dict:
        # Only scan the RESUME body — not the TARGET ROLE SKILLS header, else the
        # stub would credit JD skills to the candidate.
        body = user.split("RESUME:", 1)[1] if "RESUME:" in user else user
        text = body.lower()
        skill_vocab = ["python", "fastapi", "postgresql", "react", "aws", "docker",
                       "node.js", "django", "mysql", "kubernetes", "typescript"]
        skills = [s.title() if s != "node.js" else "Node.js"
                  for s in skill_vocab if s in text]
        exp = _first_float(re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*years", text), default=0.0)
        return {
            "skills": skills,
            "total_experience": exp,
            "relevant_experience": exp,
            "domain": "B2B SaaS" if "saas" in text else None,
            "education": ("master" if "master" in text else
                          "bachelor" if "bachelor" in text else None),
            "leadership_signal": "led team" if ("led" in text or "managed" in text) else None,
            "communication_score": 75,
            "avg_tenure_years": 2.5,
            "employment_gaps": [],
            "notice_period_days": _first_int(re.findall(r"notice[^0-9]*(\d+)", text), 30),
            "current_location": "Gurugram" if "gurugram" in text else None,
            "previous_companies": [],
            "certifications": [],
            "projects": [],
            "ats_keyword_match": None,
        }

    def _parse_jd(self, user: str) -> dict:
        return {"mandatory_skills": [], "preferred_skills": [], "locations": []}


def _first_float(matches: list[str], default: float) -> float:
    return float(matches[0]) if matches else default


def _first_int(matches: list[str], default: int) -> int:
    return int(matches[0]) if matches else default
