"""Deterministic, non-LLM rule engine (PRD Section 15 / FR-03).

These six rules run on every case, before and independent of any AI
call -- this is what keeps the app useful when Gemini is unavailable.
Each rule returns a dict: {rule_id, status: "pass"|"fail", evidence,
explanation}. Rules that don't find a relevant match in the case text
default to "pass" (nothing wrong detected), not an error -- absence of
evidence is not evidence of absence, but for this MVP "no smell found"
is a reasonable default the human reviewer can override.

The grounding check (Section 15's 7th bullet, FR-12) is intentionally
NOT here -- it depends on the AI's evidence list and runs after the
Gemini call, so it lives in grounding.py and is orchestrated in
routers/cases.py.
"""
import re
from typing import Callable, Dict, List, TypedDict


class RuleResultDict(TypedDict):
    rule_id: str
    status: str  # "pass" | "fail"
    evidence: str
    explanation: str


def _text(case) -> str:
    """Concatenate the fields rules search over, lowercased."""
    return "\n".join(
        [case.symptom or "", case.topology_notes or "", case.show_outputs or ""]
    ).lower()


def _find_lines(case, pattern: str) -> List[str]:
    rx = re.compile(pattern, re.IGNORECASE)
    lines = []
    for field in (case.symptom, case.topology_notes, case.show_outputs):
        for line in (field or "").splitlines():
            if rx.search(line):
                lines.append(line.strip())
    return lines


def rule_duplicate_ip(case) -> RuleResultDict:
    """Look for two distinct 'inet'/'ip address' assignments to the same
    IPv4 address, or an explicit 'duplicate' / conflict message."""
    text = _text(case)
    ip_pattern = re.compile(r"\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b")
    ips = ip_pattern.findall(text)
    seen = {}
    dup = None
    for ip in ips:
        seen[ip] = seen.get(ip, 0) + 1
        if seen[ip] > 1:
            dup = ip
            break
    explicit = "duplicate" in text and ("ip" in text or "address" in text)
    if dup or explicit:
        lines = _find_lines(case, dup if dup else "duplicate")
        return {
            "rule_id": "duplicate_ip",
            "status": "fail",
            "evidence": "; ".join(lines) or (dup or "duplicate address reported"),
            "explanation": "Same IPv4 address appears assigned to more than one host/interface, "
                            "or a duplicate-address condition is explicitly reported.",
        }
    return {
        "rule_id": "duplicate_ip",
        "status": "pass",
        "evidence": "",
        "explanation": "No repeated IPv4 address or duplicate-address message found in the submitted text.",
    }


def rule_wrong_mask(case) -> RuleResultDict:
    """Flag inconsistent subnet masks between two devices that should be
    on the same subnet, or a mask that looks obviously wrong (/32 or /0
    on a LAN interface, or mismatched masks mentioned in the same case)."""
    text = _text(case)

    # Collect all dotted masks and CIDR prefixes mentioned
    dotted_masks = re.findall(r"255(?:\.\d{1,3}){3}", text)
    # Match /N only when written as part of CIDR notation: <ip-or-network>/<prefix>
    # Require a dot-ended octet or a space before the slash to exclude interface names (Gi0/1).
    cidr_masks   = re.findall(r"(?:\.\d{1,3}|\s)/(\d{1,2})\b", text)

    # Explicit mismatch phrases (parentheses make precedence unambiguous)
    suspicious = (
        "wrong mask" in text
        or ("subnet mask" in text and "mismatch" in text)
        or ("subnet mask" in text and "wrong" in text)
    )

    # /32 on a LAN-ish interface is almost always wrong
    slash32_on_lan = bool(
        re.search(r"/32", text)
        and re.search(r"lan|vlan|access|trunk", text)
    )

    # More than one distinct dotted mask in the same case = likely mismatch
    distinct_dotted = len(set(dotted_masks)) > 1

    # More than one distinct CIDR prefix that aren't both /30+ (P2P)
    non_p2p_cidrs = [int(c) for c in cidr_masks if int(c) < 30]
    distinct_cidr = len(set(non_p2p_cidrs)) > 1

    if suspicious or slash32_on_lan or distinct_dotted or distinct_cidr:
        lines = _find_lines(case, r"mask|/32|255\.")
        evidence_parts = lines or dotted_masks or ["mask-related text detected"]
        return {
            "rule_id": "wrong_mask",
            "status": "fail",
            "evidence": "; ".join(evidence_parts[:4]),  # cap to avoid wall-of-text
            "explanation": (
                "Subnet mask appears inconsistent with the rest of the topology "
                "(mismatched mask between peers, or an unusually narrow mask on a LAN interface)."
            ),
        }
    return {
        "rule_id": "wrong_mask",
        "status": "pass",
        "evidence": "",
        "explanation": "No mask mismatch or suspicious mask value found in the submitted text.",
    }



def rule_gateway_mismatch(case) -> RuleResultDict:
    """Flag when a configured default gateway is not in the same /24 as
    the host's own IP, or when text explicitly says the gateway is
    unreachable / outside the subnet."""
    text = _text(case)
    explicit = any(
        phrase in text
        for phrase in ("gateway outside", "gateway unreachable", "wrong gateway", "gateway mismatch")
    )
    host_ip = re.search(r"ip(?:\s*address)?[:\s]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", text)
    gw_ip = re.search(r"gateway[:\s]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", text)
    subnet_fail = False
    if host_ip and gw_ip:
        host_octets = host_ip.group(1).split(".")[:3]
        gw_octets = gw_ip.group(1).split(".")[:3]
        subnet_fail = host_octets != gw_octets
    if explicit or subnet_fail:
        lines = _find_lines(case, "gateway")
        return {
            "rule_id": "gateway_mismatch",
            "status": "fail",
            "evidence": "; ".join(lines) or "gateway/host subnet mismatch",
            "explanation": "The configured default gateway is not on the same subnet as the host, "
                            "or the case explicitly reports the gateway as wrong/unreachable.",
        }
    return {
        "rule_id": "gateway_mismatch",
        "status": "pass",
        "evidence": "",
        "explanation": "Gateway address is consistent with the host subnet, or no gateway mismatch was reported.",
    }


def rule_interface_down(case) -> RuleResultDict:
    """Physical/administrative down state (v4.1 fix: this is what made
    Layer 1 a required OSI enum value)."""
    lines = _find_lines(
        case, r"administratively down|line protocol is down|status:\s*down|interface.*down"
    )
    if lines:
        return {
            "rule_id": "interface_down",
            "status": "fail",
            "evidence": "; ".join(lines),
            "explanation": "Show output indicates an interface is administratively down or its "
                            "line protocol is down (Layer 1/2 fault).",
        }
    return {
        "rule_id": "interface_down",
        "status": "pass",
        "evidence": "",
        "explanation": "No interface reported as down in the submitted show output.",
    }


def rule_missing_vlan(case) -> RuleResultDict:
    lines = _find_lines(
        case, r"vlan\s*\d+.*not found|missing vlan|vlan.*not (?:configured|active)|access vlan.*mismatch"
    )
    if lines or ("vlan" in _text(case) and "missing" in _text(case)):
        return {
            "rule_id": "missing_vlan",
            "status": "fail",
            "evidence": "; ".join(lines) or "VLAN-related issue mentioned",
            "explanation": "A VLAN referenced by the port/trunk configuration is missing, inactive, "
                            "or mismatched with what the topology expects.",
        }
    return {
        "rule_id": "missing_vlan",
        "status": "pass",
        "evidence": "",
        "explanation": "No missing/mismatched VLAN condition found in the submitted text.",
    }


def rule_missing_route(case) -> RuleResultDict:
    lines = _find_lines(
        case, r"no route|network unreachable|missing route|destination.*unreachable|routing table.*no entry"
    )
    if lines:
        return {
            "rule_id": "missing_route",
            "status": "fail",
            "evidence": "; ".join(lines),
            "explanation": "Show output or symptom text indicates a destination network has no route "
                            "in the routing table.",
        }
    return {
        "rule_id": "missing_route",
        "status": "pass",
        "evidence": "",
        "explanation": "No missing-route condition found in the submitted text.",
    }


RULES: Dict[str, Callable] = {
    "duplicate_ip": rule_duplicate_ip,
    "wrong_mask": rule_wrong_mask,
    "gateway_mismatch": rule_gateway_mismatch,
    "interface_down": rule_interface_down,
    "missing_vlan": rule_missing_vlan,
    "missing_route": rule_missing_route,
}


def run_rule_engine(case) -> List[RuleResultDict]:
    """Run all six deterministic rules against a case. Order is fixed so
    the UI list is stable across runs."""
    return [RULES[rule_id](case) for rule_id in RULES]
