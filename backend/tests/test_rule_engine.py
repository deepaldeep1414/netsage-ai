from types import SimpleNamespace

from app.rule_engine import run_rule_engine


def make_case(symptom="", topology_notes="", show_outputs=""):
    return SimpleNamespace(
        symptom=symptom, topology_notes=topology_notes, show_outputs=show_outputs
    )


def get(results, rule_id):
    return next(r for r in results if r["rule_id"] == rule_id)


class TestDuplicateIP:
    def test_known_bad_detects_duplicate(self):
        case = make_case(
            show_outputs="Router1 Gi0/0: 192.168.10.1\nRouter2 Gi0/1: 192.168.10.1\nDuplicate IP address detected"
        )
        results = run_rule_engine(case)
        assert get(results, "duplicate_ip")["status"] == "fail"

    def test_known_good_passes(self):
        case = make_case(show_outputs="Router1 Gi0/0: 192.168.10.1\nRouter2 Gi0/1: 192.168.20.1")
        results = run_rule_engine(case)
        assert get(results, "duplicate_ip")["status"] == "pass"


class TestInterfaceDown:
    def test_known_bad_admin_down(self):
        case = make_case(show_outputs="GigabitEthernet0/0  unassigned  YES unset  administratively down  down")
        results = run_rule_engine(case)
        assert get(results, "interface_down")["status"] == "fail"

    def test_known_good_up_up(self):
        case = make_case(show_outputs="GigabitEthernet0/0  192.168.10.1  YES manual  up  up")
        results = run_rule_engine(case)
        assert get(results, "interface_down")["status"] == "pass"


class TestMissingVlan:
    def test_known_bad_missing_vlan(self):
        case = make_case(symptom="missing VLAN assignment on the access port")
        results = run_rule_engine(case)
        assert get(results, "missing_vlan")["status"] == "fail"

    def test_known_good(self):
        case = make_case(symptom="host connects fine, VLAN 10 works as expected")
        results = run_rule_engine(case)
        assert get(results, "missing_vlan")["status"] == "pass"


class TestGatewayMismatch:
    def test_known_bad_subnet_mismatch(self):
        case = make_case(show_outputs="ip address 192.168.10.15\ngateway: 192.168.20.1")
        results = run_rule_engine(case)
        assert get(results, "gateway_mismatch")["status"] == "fail"

    def test_known_good_same_subnet(self):
        case = make_case(show_outputs="ip address 192.168.10.15\ngateway: 192.168.10.1")
        results = run_rule_engine(case)
        assert get(results, "gateway_mismatch")["status"] == "pass"


class TestMissingRoute:
    def test_known_bad(self):
        case = make_case(show_outputs="Router1# ping 192.168.90.5\nDestination unreachable, no route")
        results = run_rule_engine(case)
        assert get(results, "missing_route")["status"] == "fail"

    def test_known_good(self):
        case = make_case(show_outputs="192.168.90.0/24 is directly connected, Gi0/0")
        results = run_rule_engine(case)
        assert get(results, "missing_route")["status"] == "pass"


class TestWrongMask:
    def test_known_bad_slash32_on_vlan(self):
        case = make_case(show_outputs="access vlan interface configured with /32 mask on LAN")
        results = run_rule_engine(case)
        assert get(results, "wrong_mask")["status"] == "fail"

    def test_known_bad_distinct_dotted_masks(self):
        """Two peers with different dotted masks should be flagged."""
        case = make_case(
            show_outputs=(
                "SW-01 Gi0/1 ip address 192.168.10.1 255.255.255.0\n"
                "SW-02 Gi0/1 ip address 192.168.10.2 255.255.0.0"
            )
        )
        results = run_rule_engine(case)
        assert get(results, "wrong_mask")["status"] == "fail"

    def test_known_good(self):
        case = make_case(show_outputs="interface uses 255.255.255.0 consistently across peers")
        results = run_rule_engine(case)
        assert get(results, "wrong_mask")["status"] == "pass"


def test_all_six_rules_always_run():
    case = make_case()
    results = run_rule_engine(case)
    ids = {r["rule_id"] for r in results}
    assert ids == {
        "duplicate_ip", "wrong_mask", "gateway_mismatch",
        "interface_down", "missing_vlan", "missing_route",
    }
