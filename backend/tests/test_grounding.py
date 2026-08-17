from types import SimpleNamespace

from app.grounding import check_evidence_grounding


def make_case(symptom="", topology_notes="", show_outputs=""):
    return SimpleNamespace(
        symptom=symptom, topology_notes=topology_notes, show_outputs=show_outputs
    )


def test_evidence_fully_present_is_not_flagged():
    case = make_case(
        show_outputs="GigabitEthernet0/0 is administratively down, line protocol is down"
    )
    evidence = [{"observation": "GigabitEthernet0/0 is administratively down", "source": "show_output", "supports": "root_cause"}]
    flags = check_evidence_grounding(evidence, case)
    assert flags == []


def test_evidence_fully_absent_is_flagged():
    case = make_case(show_outputs="VLAN 10 access port configured correctly")
    evidence = [{"observation": "duplicate IP address 10.5.5.5 detected on Serial0/2/0", "source": "show_output", "supports": "root_cause"}]
    flags = check_evidence_grounding(evidence, case)
    assert len(flags) == 1
    assert "10.5.5.5" in flags[0]["observation"]


def test_evidence_partially_present_is_not_flagged():
    # As long as at least one meaningful keyword overlaps, we don't flag --
    # partial grounding is still grounding for this cheap first-pass check.
    case = make_case(symptom="PC0 shows an APIPA address and cannot reach the gateway")
    evidence = [{"observation": "PC0 has an APIPA address because the DHCP pool network is misconfigured", "source": "symptom", "supports": "root_cause"}]
    flags = check_evidence_grounding(evidence, case)
    assert flags == []


def test_multiple_evidence_items_mixed():
    case = make_case(show_outputs="access-lists 101 deny icmp host 192.168.20.10 host 192.168.30.5")
    evidence = [
        {"observation": "ACL 101 denies ICMP from 192.168.20.10 to 192.168.30.5", "source": "show_output", "supports": "root_cause"},
        {"observation": "Server1 has a host-based firewall blocking all traffic", "source": "show_output", "supports": "alt_cause"},
    ]
    flags = check_evidence_grounding(evidence, case)
    assert len(flags) == 1
    assert "firewall" in flags[0]["observation"]


def test_empty_evidence_list_returns_no_flags():
    case = make_case(show_outputs="anything")
    assert check_evidence_grounding([], case) == []
