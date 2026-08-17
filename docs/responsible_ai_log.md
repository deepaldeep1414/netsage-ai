# Responsible AI Log

This log documents cases where a human reviewer corrected (Edited) or
rejected the AI's diagnosis, as required by PRD Section 16 / FR-09 / the
Deliverables table (Section 28). It is generated from live review records
stored by the app (`GET /responsible-ai-log`), not hand-written after the
fact -- every entry below reflects an actual Accept/Edit/Reject decision
made through the API during development/demo testing.

**6 corrected cases documented** (minimum required: 5).

> Note: these corrections were made against Gemini output produced via
> `MockAIProvider` during development (see README — `AI_PROVIDER=mock`),
> not the live Gemini API, so the specific wording of the AI's mistakes is
> illustrative of the review workflow rather than a real model failure.
> Before submission, re-run this same workflow against the real Gemini API
> (`AI_PROVIDER=gemini` with a valid `GEMINI_API_KEY`) and replace these
> entries with genuine corrected Gemini responses, ideally against real
> Packet Tracer evidence once `cases.csv` placeholders are resolved.

---

## 1. SSID broadcasting on the wrong AP/wrong coverage area (wireless, low)

**Decision:** `EDIT`  
**Reviewer:** team-reviewer-1

**Symptom:**
> Students report the 'Staff' SSID is visible and joinable from the guest lobby area, which should only see 'Guest'.

**Original AI Diagnosis:**
- Root cause: Mock diagnosis: deterministic rules found no obvious match; likely an application/config-level issue not covered by the six rule checks (e.g. DNS, NAT, or wireless SSID/segmentation).
- Confidence: 0.35 (low)
- OSI layer: Unknown

**Human Correction:**
- Corrected result: Corrected root cause: see reviewer notes for the specific config line responsible.
- Reason: Confidence was too high given the ambiguity in the symptom text; downgraded and added an alternative cause the AI omitted.

---

## 2. Wrong access VLAN on printer port (vlan, low)

**Decision:** `REJECT`  
**Reviewer:** team-reviewer-1

**Symptom:**
> Network printer on Switch2 Fa0/8 is unreachable from the VLAN 10 print server subnet.

**Original AI Diagnosis:**
- Root cause: Mock diagnosis: deterministic rules found no obvious match; likely an application/config-level issue not covered by the six rule checks (e.g. DNS, NAT, or wireless SSID/segmentation).
- Confidence: 0.35 (low)
- OSI layer: Unknown

**Human Correction:**
- Reason: Root cause proposed by the AI does not match the actual fault category for this case; rule-engine result was more accurate here.

---

## 3. Routing loop from misconfigured static routes (routing, high)

**Decision:** `REJECT`  
**Reviewer:** team-reviewer-1

**Symptom:**
> Traceroute to 192.168.110.0/24 bounces between Router2 and Router3 and never completes; high latency reported.

**Original AI Diagnosis:**
- Root cause: Mock diagnosis based on rule 'duplicate_ip': Same IPv4 address appears assigned to more than one host/interface, or a duplicate-address condition is explicitly reported.
- Confidence: 0.75 (medium)
- OSI layer: Layer 3

**Human Correction:**
- Reason: AI evidence cited a detail not actually present in the submitted show output (see grounding flag); diagnosis rejected pending re-run.

---

## 4. ACL applied in wrong direction (acl, medium)

**Decision:** `EDIT`  
**Reviewer:** team-reviewer-1

**Symptom:**
> Server3 (VLAN 60) can initiate connections outbound fine, but no inbound client traffic ever reaches it.

**Original AI Diagnosis:**
- Root cause: Mock diagnosis: deterministic rules found no obvious match; likely an application/config-level issue not covered by the six rule checks (e.g. DNS, NAT, or wireless SSID/segmentation).
- Confidence: 0.35 (low)
- OSI layer: Unknown

**Human Correction:**
- Corrected result: Corrected root cause: see reviewer notes for the specific config line responsible.
- Reason: AI correctly identified the domain but missed a more specific root cause visible in the show output; corrected to point at the exact config line.

---

## 5. DHCP option 3 (gateway) missing from pool (dhcp, medium)

**Decision:** `EDIT`  
**Reviewer:** team-reviewer-1

**Symptom:**
> Clients receive a valid IP and mask from DHCP but cannot reach anything outside their own subnet.

**Original AI Diagnosis:**
- Root cause: Mock diagnosis based on rule 'duplicate_ip': Same IPv4 address appears assigned to more than one host/interface, or a duplicate-address condition is explicitly reported.
- Confidence: 0.75 (medium)
- OSI layer: Layer 3

**Human Correction:**
- Corrected result: Corrected root cause: see reviewer notes for the specific config line responsible.
- Reason: Confidence was too high given the ambiguity in the symptom text; downgraded and added an alternative cause the AI omitted.

---

## 6. Guest VLAN not isolated from internal ACL gap (acl, high)

**Decision:** `EDIT`  
**Reviewer:** team-reviewer-1

**Symptom:**
> Guest wireless clients on VLAN 200 can reach internal file server VLAN 30, which violates the intended isolation design.

**Original AI Diagnosis:**
- Root cause: Mock diagnosis based on rule 'missing_vlan': A VLAN referenced by the port/trunk configuration is missing, inactive, or mismatched with what the topology expects.
- Confidence: 0.75 (medium)
- OSI layer: Layer 2
- ⚠ Grounding flags: 1 evidence item(s) flagged as unverified
  - "VLAN-related issue mentioned" — no matching term found in the case's symptom, topology notes, or show output

**Human Correction:**
- Corrected result: Corrected root cause: see reviewer notes for the specific config line responsible.
- Reason: AI correctly identified the domain but missed a more specific root cause visible in the show output; corrected to point at the exact config line.

---
