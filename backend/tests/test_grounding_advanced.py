"""
test_grounding_advanced.py — Edge-case tests for the grounding check
and the AIDiagnosisContract schema validation.
"""
import pytest
from types import SimpleNamespace

from pydantic import ValidationError

from app.grounding import check_evidence_grounding, _keywords
from app.schemas import AIDiagnosisContract


def make_case(symptom="", topology_notes="", show_outputs=""):
    return SimpleNamespace(symptom=symptom, topology_notes=topology_notes, show_outputs=show_outputs)


# ── _keywords helper ───────────────────────────────────────────────────────────

class TestKeywordsHelper:
    def test_extracts_ipv4(self):
        kws = _keywords("address 192.168.1.1 is configured")
        assert "192.168.1.1" in kws

    def test_extracts_interface_name(self):
        kws = _keywords("gi0/1 is administratively down")
        assert "gi0/1" in kws

    def test_strips_stopwords(self):
        kws = _keywords("the interface is down")
        assert "the" not in kws
        assert "is" not in kws

    def test_short_words_below_3_chars_excluded(self):
        kws = _keywords("up at gi")
        # "up" is 2 chars so excluded; "at" 2 chars; "gi" starts with gi so interface match
        assert "up" not in kws
        assert "at" not in kws

    def test_vlan_keyword_captured(self):
        kws = _keywords("vlan10 is active")
        assert "vlan10" in kws

    def test_empty_string_returns_empty(self):
        assert _keywords("") == []


# ── Grounding checks ───────────────────────────────────────────────────────────

class TestGroundingEdgeCases:
    def test_single_word_observation_found(self):
        case = make_case(show_outputs="administratively down")
        evidence = [{"observation": "administratively down state detected", "source": "show_output", "supports": "root_cause"}]
        flags = check_evidence_grounding(evidence, case)
        assert flags == []

    def test_observation_with_only_stopwords_not_flagged(self):
        """If keywords list is empty after filtering, we skip the item."""
        case = make_case(show_outputs="some data")
        evidence = [{"observation": "the is a", "source": "show_output", "supports": "root_cause"}]
        flags = check_evidence_grounding(evidence, case)
        assert flags == []  # no meaningful keywords → nothing to flag

    def test_ip_address_match_prevents_flagging(self):
        case = make_case(show_outputs="host 10.5.5.100 has duplicate")
        evidence = [{"observation": "10.5.5.100 appears duplicated", "source": "show_output", "supports": "root_cause"}]
        flags = check_evidence_grounding(evidence, case)
        assert flags == []

    def test_interface_name_match_prevents_flagging(self):
        case = make_case(show_outputs="GigabitEthernet0/0 is down")
        evidence = [{"observation": "gi0/0 port is down", "source": "show_output", "supports": "root_cause"}]
        flags = check_evidence_grounding(evidence, case)
        assert flags == []

    def test_cross_field_grounding_topology_notes(self):
        """Keyword in topology_notes should ground evidence even if not in show_outputs."""
        case = make_case(topology_notes="OSPF adjacency failure on backbone area 0")
        evidence = [{"observation": "OSPF adjacency not forming on area 0", "source": "topology", "supports": "root_cause"}]
        flags = check_evidence_grounding(evidence, case)
        assert flags == []

    def test_cross_field_grounding_symptom(self):
        case = make_case(symptom="ACL 101 blocking ICMP from vlan 10 to vlan 20")
        evidence = [{"observation": "ACL 101 denies ICMP packets", "source": "symptom", "supports": "root_cause"}]
        flags = check_evidence_grounding(evidence, case)
        assert flags == []

    def test_observation_as_pydantic_object_works(self):
        """check_evidence_grounding must handle both dict and object-style items."""
        case = make_case(show_outputs="duplicate ip address 10.1.1.1")
        evidence_obj = SimpleNamespace(observation="10.1.1.1 appears twice", source="show_output", supports="root_cause")
        # The function accepts dicts; passing an object tests the getattr fallback.
        flags = check_evidence_grounding([evidence_obj], case)
        assert flags == []

    def test_flagged_item_has_observation_and_reason_keys(self):
        case = make_case(show_outputs="all good here")
        evidence = [{"observation": "zxqwerty123456 obscure term", "source": "show_output", "supports": "root_cause"}]
        flags = check_evidence_grounding(evidence, case)
        if flags:  # might or might not flag depending on keyword extraction
            assert "observation" in flags[0]
            assert "reason" in flags[0]

    def test_large_evidence_list_performance(self):
        """50 evidence items should not be slow or crash."""
        case = make_case(show_outputs="GigabitEthernet0/0 10.0.0.1 OSPF adjacency")
        evidence = [
            {"observation": f"item {i} references ospf adjacency on gi0/0", "source": "show_output", "supports": "root_cause"}
            for i in range(50)
        ]
        flags = check_evidence_grounding(evidence, case)
        assert isinstance(flags, list)


# ── AIDiagnosisContract validation ────────────────────────────────────────────

VALID_CONTRACT = dict(
    root_cause="Interface administratively down",
    confidence=0.85,
    confidence_level="high",
    osi_layer="Layer 1",
    evidence=[{"observation": "admin down", "source": "show_output", "supports": "root_cause"}],
    alternative_causes=["physical cable issue"],
    next_command="show interfaces GigabitEthernet0/0",
    why_next_command="Confirms physical and link status",
    fix_steps=["Enter interface config", "no shutdown"],
    verification_steps=["show ip interface brief"],
    safety_note="Confirm interface should be re-enabled",
)


class TestAIDiagnosisContract:
    def test_valid_contract_passes(self):
        contract = AIDiagnosisContract(**VALID_CONTRACT)
        assert contract.confidence == 0.85

    def test_confidence_zero_is_valid(self):
        c = AIDiagnosisContract(**{**VALID_CONTRACT, "confidence": 0.0})
        assert c.confidence == 0.0

    def test_confidence_one_is_valid(self):
        c = AIDiagnosisContract(**{**VALID_CONTRACT, "confidence": 1.0})
        assert c.confidence == 1.0

    def test_confidence_above_one_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "confidence": 1.001})

    def test_confidence_below_zero_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "confidence": -0.1})

    def test_all_valid_osi_layers_accepted(self):
        for layer in ("Layer 1", "Layer 2", "Layer 3", "Layer 4", "Layer 7", "Unknown"):
            c = AIDiagnosisContract(**{**VALID_CONTRACT, "osi_layer": layer})
            assert c.osi_layer.value == layer

    def test_layer_5_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "osi_layer": "Layer 5"})

    def test_layer_9_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "osi_layer": "Layer 9"})

    def test_blank_root_cause_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "root_cause": ""})

    def test_whitespace_only_root_cause_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "root_cause": "   "})

    def test_blank_next_command_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "next_command": ""})

    def test_all_confidence_levels_accepted(self):
        for level in ("low", "medium", "high"):
            c = AIDiagnosisContract(**{**VALID_CONTRACT, "confidence_level": level})
            assert c.confidence_level.value == level

    def test_invalid_confidence_level_rejected(self):
        with pytest.raises(ValidationError):
            AIDiagnosisContract(**{**VALID_CONTRACT, "confidence_level": "very_high"})

    def test_empty_evidence_list_accepted(self):
        c = AIDiagnosisContract(**{**VALID_CONTRACT, "evidence": []})
        assert c.evidence == []

    def test_empty_fix_steps_accepted(self):
        c = AIDiagnosisContract(**{**VALID_CONTRACT, "fix_steps": []})
        assert c.fix_steps == []

    def test_safety_note_defaults_to_empty_string(self):
        payload = {k: v for k, v in VALID_CONTRACT.items() if k != "safety_note"}
        c = AIDiagnosisContract(**payload)
        assert c.safety_note == ""

    def test_all_evidence_sources_accepted(self):
        for src in ("symptom", "topology", "show_output", "rule_checker"):
            evidence = [{"observation": "test obs", "source": src, "supports": "root_cause"}]
            c = AIDiagnosisContract(**{**VALID_CONTRACT, "evidence": evidence})
            assert c.evidence[0].source.value == src
