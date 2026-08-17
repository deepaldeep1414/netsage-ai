import pytest
from pydantic import ValidationError

from app.ai_provider import MockAIProvider, GeminiProvider, AIProviderError
from app.schemas import AIDiagnosisContract


def sample_case_context(rule_status="fail"):
    return {
        "title": "Test case",
        "issue_type": "vlan",
        "severity": "medium",
        "symptom": "PC cannot reach anything",
        "topology_notes": "VLAN 10 access port",
        "show_outputs": "interface administratively down",
        "rule_results": [
            {"rule_id": "interface_down", "status": rule_status,
             "evidence": "administratively down", "explanation": "interface is down"}
        ],
    }


def test_mock_provider_returns_valid_contract_shape():
    provider = MockAIProvider()
    result = provider.diagnose(sample_case_context())
    # Must validate cleanly against the real contract.
    validated = AIDiagnosisContract(**result)
    assert 0.0 <= validated.confidence <= 1.0
    assert validated.osi_layer.value in {"Layer 1", "Layer 2", "Layer 3", "Layer 4", "Layer 7", "Unknown"}


def test_mock_provider_no_failed_rules_still_valid():
    provider = MockAIProvider()
    result = provider.diagnose(sample_case_context(rule_status="pass"))
    validated = AIDiagnosisContract(**result)
    assert validated.confidence_level.value == "low"


def test_gemini_provider_raises_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    provider = GeminiProvider(api_key=None)
    with pytest.raises(AIProviderError):
        provider.diagnose(sample_case_context())


def test_gemini_provider_mocked_success(monkeypatch):
    """Mock the google.generativeai SDK entirely so this test never hits
    the network (PRD Section 24: 'mocked response, don't burn quota in CI')."""
    import sys
    import types

    fake_module = types.ModuleType("google.generativeai")

    class FakeResponse:
        text = '''{
            "root_cause": "Interface administratively down",
            "confidence": 0.9,
            "confidence_level": "high",
            "osi_layer": "Layer 1",
            "evidence": [{"observation": "administratively down", "source": "show_output", "supports": "root_cause"}],
            "alternative_causes": [],
            "next_command": "no shutdown",
            "why_next_command": "re-enables the interface",
            "fix_steps": ["issue no shutdown"],
            "verification_steps": ["show ip interface brief"],
            "safety_note": "confirm interface should be enabled"
        }'''

    class FakeModel:
        def __init__(self, *a, **kw):
            pass

        def generate_content(self, prompt, generation_config=None):
            return FakeResponse()

    fake_module.configure = lambda **kw: None
    fake_module.GenerativeModel = FakeModel

    google_pkg = types.ModuleType("google")
    google_pkg.generativeai = fake_module
    monkeypatch.setitem(sys.modules, "google", google_pkg)
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_module)

    provider = GeminiProvider(api_key="fake-key-for-test")
    result = provider.diagnose(sample_case_context())
    validated = AIDiagnosisContract(**{k: v for k, v in result.items() if not k.startswith("_")})
    assert validated.osi_layer.value == "Layer 1"
    assert validated.confidence == 0.9


def test_gemini_provider_bad_json_raises(monkeypatch):
    import sys
    import types

    fake_module = types.ModuleType("google.generativeai")

    class FakeResponse:
        text = "not valid json at all"

    class FakeModel:
        def __init__(self, *a, **kw):
            pass

        def generate_content(self, prompt, generation_config=None):
            return FakeResponse()

    fake_module.configure = lambda **kw: None
    fake_module.GenerativeModel = FakeModel

    google_pkg = types.ModuleType("google")
    google_pkg.generativeai = fake_module
    monkeypatch.setitem(sys.modules, "google", google_pkg)
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_module)

    provider = GeminiProvider(api_key="fake-key-for-test")
    with pytest.raises(AIProviderError):
        provider.diagnose(sample_case_context())


def test_contract_rejects_out_of_range_confidence():
    with pytest.raises(ValidationError):
        AIDiagnosisContract(
            root_cause="x", confidence=1.5, confidence_level="high",
            osi_layer="Layer 1", evidence=[], alternative_causes=[],
            next_command="y", why_next_command="z", fix_steps=[], verification_steps=[],
        )


def test_contract_rejects_invalid_osi_layer():
    with pytest.raises(ValidationError):
        AIDiagnosisContract(
            root_cause="x", confidence=0.5, confidence_level="high",
            osi_layer="Layer 9", evidence=[], alternative_causes=[],
            next_command="y", why_next_command="z", fix_steps=[], verification_steps=[],
        )
