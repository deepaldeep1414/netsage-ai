"""Automated grounding check (PRD Section 15 grounding bullet, FR-06/FR-12,
v4.1's second closed gap: this was "asserted in the prompt but never
verified in code" in v4).

For each evidence[].observation the AI returned, check whether its key
terms appear in the case's symptom + topology_notes + show_outputs. If
not, flag it as "unverified evidence". This is a *cheap first-pass
signal* for the human reviewer -- it does NOT prove the AI is right or
wrong (Section 6 non-goal), and it never blocks the diagnosis from
being displayed (Section 15 / Section 23).
"""
import re
from typing import List

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "to", "of", "in", "on", "at", "for", "and", "or", "but", "with",
    "this", "that", "it", "its", "as", "by", "from", "has", "have",
    "had", "not", "no", "does", "do", "did", "which", "than", "then",
}


def _keywords(text: str) -> List[str]:
    """Pull out meaningful tokens: words >=3 chars (skipping stopwords),
    plus anything that looks like an IP address, interface name, or
    VLAN/port number -- those are the terms that actually matter for
    grounding in a networking context."""
    tokens = re.findall(r"[A-Za-z0-9\./\-:]+", text.lower())
    keywords = []
    for tok in tokens:
        if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", tok):  # IPv4
            keywords.append(tok)
        elif re.match(r"^(gi|fa|se|vlan|eth|te)\d*\S*$", tok):  # interface-ish
            keywords.append(tok)
        elif len(tok) >= 3 and tok not in STOPWORDS:
            keywords.append(tok)
    return keywords


def check_evidence_grounding(evidence_list: List[dict], case) -> List[dict]:
    """Returns the subset of evidence observations that have no
    keyword overlap with the case's source text. Each flag is
    {"observation": ..., "reason": ...}.
    """
    source_text = "\n".join(
        [case.symptom or "", case.topology_notes or "", case.show_outputs or ""]
    ).lower()
    source_keywords = set(_keywords(source_text))

    flags = []
    for item in evidence_list:
        observation = item.get("observation", "") if isinstance(item, dict) else getattr(item, "observation", "")
        if not observation:
            continue
        obs_keywords = _keywords(observation)
        if not obs_keywords:
            continue
        overlap = [kw for kw in obs_keywords if kw in source_keywords]
        # Require at least one meaningful overlapping term; if the
        # observation is entirely generic filler that's still a weak
        # grounding signal, so err toward flagging it.
        if not overlap:
            flags.append({
                "observation": observation,
                "reason": "no matching term found in the case's symptom, topology notes, or show output",
            })
    return flags
