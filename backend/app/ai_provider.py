"""AIProvider interface (PRD Section 12): a single small interface
with one `diagnose(case_context) -> dict` method. This is deliberately
minimal -- Section 4 keeps "add Groq as a second provider" a Stretch
item, but this interface is shaped so adding it later is a same-day
task (new class implementing the same method) instead of a rewrite.

Both providers return a plain dict shaped like AIDiagnosisContract (or
raise an exception). They never write to the DB and never decide the
fallback -- that decision (validate -> store vs. fall back) lives in
routers/cases.py, per FR-05/FR-07.
"""
import json
import os
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "diagnose_prompt.md"


class AIProviderError(Exception):
    """Raised when the provider call fails outright (network error,
    missing key, API error). Callers treat this identically to a
    validation failure -- both trigger the rule-only fallback."""


class AIProvider(ABC):
    @abstractmethod
    def diagnose(self, case_context: dict) -> dict:
        """Return a dict matching the AIDiagnosisContract shape, or
        raise AIProviderError."""
        raise NotImplementedError


def build_prompt(case_context: dict) -> str:
    """Fill the user-prompt template section of diagnose_prompt.md with
    this case's data. We don't re-send the whole markdown file (the
    few-shot examples are baked into the system instructions passed to
    the model separately) -- this builds just the per-case block."""
    rule_summary_lines = []
    for r in case_context.get("rule_results", []):
        rule_summary_lines.append(f"- {r['rule_id']}: {r['status']} ({r.get('explanation', '')})")
    rule_summary = "\n".join(rule_summary_lines) or "(no rule engine results available)"

    return f"""CASE
Title: {case_context.get('title', '')}
Issue type: {case_context.get('issue_type', '')}
Severity: {case_context.get('severity', '')}

Symptom:
{case_context.get('symptom', '')}

Topology notes:
{case_context.get('topology_notes', '')}

Show-command output:
{case_context.get('show_outputs', '')}

DETERMINISTIC RULE ENGINE RESULTS (for context; you may reference these
as source "rule_checker" evidence, but you must still independently
reason about the root cause):
{rule_summary}

Respond with the JSON object only, matching the schema in the system
instructions exactly. No markdown fences, no prose before or after the
JSON.
"""


def _system_instructions() -> str:
    """Extract just the 'System prompt' + schema + few-shot section from
    the markdown prompt file, stripping the surrounding doc commentary,
    so we don't ship doc-authoring notes to the model."""
    text = PROMPT_PATH.read_text(encoding="utf-8")
    start = text.find("## System prompt")
    end = text.find("## User prompt template")
    return text[start:end].strip() if start != -1 and end != -1 else text


class MockAIProvider(AIProvider):
    """Deterministic, no-network provider used in tests and by default
    in dev (PRD Risk table: 'Use MockAIProvider for most dev/testing;
    only hit the real API for final checks and the actual demo').

    It produces a plausible-looking diagnosis derived from the rule
    engine results so the full pipeline (validation, grounding, review,
    dashboard) is exercisable without any API key or network access.
    """

    def diagnose(self, case_context: dict) -> dict:
        rule_results = case_context.get("rule_results", [])
        failed = [r for r in rule_results if r["status"] == "fail"]

        if failed:
            top = failed[0]
            root_cause = f"Mock diagnosis based on rule '{top['rule_id']}': {top['explanation']}"
            confidence = 0.75
            confidence_level = "medium"
            evidence = [
                {
                    "observation": top["evidence"] or top["explanation"],
                    "source": "rule_checker",
                    "supports": "root_cause",
                }
            ]
            layer_map = {
                "interface_down": "Layer 1",
                "duplicate_ip": "Layer 3",
                "wrong_mask": "Layer 3",
                "gateway_mismatch": "Layer 3",
                "missing_vlan": "Layer 2",
                "missing_route": "Layer 3",
            }
            osi_layer = layer_map.get(top["rule_id"], "Unknown")
            next_command = "show running-config on the affected device"
        else:
            root_cause = ("Mock diagnosis: deterministic rules found no obvious match; "
                          "likely an application/config-level issue not covered by the six rule checks "
                          "(e.g. DNS, NAT, or wireless SSID/segmentation).")
            confidence = 0.35
            confidence_level = "low"
            evidence = [
                {
                    "observation": (case_context.get("symptom", "")[:120] or "symptom text provided"),
                    "source": "symptom",
                    "supports": "root_cause",
                }
            ]
            osi_layer = "Unknown"
            next_command = "show running-config and show ip interface brief on the affected device"

        return {
            "root_cause": root_cause,
            "confidence": confidence,
            "confidence_level": confidence_level,
            "osi_layer": osi_layer,
            "evidence": evidence,
            "alternative_causes": ["Alternative cause not distinguished by mock provider"],
            "next_command": next_command,
            "why_next_command": "Confirms current device state before proposing a fix (mock rationale).",
            "fix_steps": ["Review the flagged configuration line and correct it to match the intended topology."],
            "verification_steps": ["Re-run the affected show command and confirm the fault condition clears."],
            "safety_note": "This is a MockAIProvider response used for local development/testing, not a real Gemini call.",
        }


class GeminiProvider(AIProvider):
    """Real Gemini free-tier provider. Any failure (missing key, SDK
    exception, non-JSON response) raises AIProviderError so the caller
    falls back to the rule-engine-only result (FR-07)."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.model_name = model or os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

    def diagnose(self, case_context: dict) -> dict:
        if not self.api_key:
            raise AIProviderError("GEMINI_API_KEY is not set")

        try:
            import google.generativeai as genai
        except ImportError as e:
            raise AIProviderError(f"google-generativeai SDK not installed: {e}") from e

        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(
                self.model_name,
                system_instruction=_system_instructions(),
            )
            prompt = build_prompt(case_context)
            response = model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"},
            )
            raw_text = response.text
        except Exception as e:  # noqa: BLE001 - any SDK/network failure -> fallback
            raise AIProviderError(f"Gemini call failed: {e}") from e

        cleaned = re.sub(r"^```(json)?|```$", "", raw_text.strip(), flags=re.MULTILINE).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise AIProviderError(f"Gemini returned non-JSON output: {e}") from e

        data["_raw_response"] = raw_text
        return data


def get_provider() -> AIProvider:
    """Factory used by the API layer. AI_PROVIDER=mock forces the mock
    provider (useful for demos without burning API quota); anything
    else defaults to Gemini, which itself raises AIProviderError (->
    fallback) if the key is missing."""
    choice = os.environ.get("AI_PROVIDER", "gemini").lower()
    if choice == "mock":
        return MockAIProvider()
    return GeminiProvider()
