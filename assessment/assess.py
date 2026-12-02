"""Evaluate analyst-coded clauses and print a v1.0 institutional review record."""
import argparse
import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLAIMS = {
    "holder_on_underlying_share_register": "direct_share",
    "holder_has_entitlement_in_held_shares": "custodial_entitlement",
    "holder_owns_separate_stock_linked_security": "linked_security",
    "holder_is_party_to_single_stock_swap": "security_based_swap",
}
# Labels are ordered 1–3 within each dimension. They are ordinal review grades.
ANCHORS = {
    "redemption": ("on_demand", "fixed_window", "issuer_may_suspend"),
    "dividend": ("shareholder_right", "formula_pass_through", "optional_or_excluded"),
    "intermediary_failure": ("direct_register", "claim_on_segregated_assets", "unsecured_estate_claim"),
    "jurisdiction": ("single_regime", "documented_cross_border_route", "unresolved_conflict_of_laws"),
    "transfer": ("unrestricted", "approved_wallets", "consent_per_transfer"),
}


def classify(holder_facts):
    """A single leg must have one supported positive and three supported negatives."""
    if set(holder_facts) - CLAIMS.keys():
        raise ValueError("Unknown holder-claim indicator")
    for value in holder_facts.values():
        if value is not None and type(value) is not bool:
            raise ValueError("Holder indicators must be JSON true, false or null")
    if any(holder_facts.get(key) is None for key in CLAIMS):
        return "unresolved"
    matches = [category for key, category in CLAIMS.items() if holder_facts[key]]
    return matches[0] if len(matches) == 1 else "unresolved"


def grade(axis, observation, evidence_paths):
    """Use the strongest compatible term. Distinguish missing/contradictory evidence."""
    if observation is None:
        return None
    status = observation["status"]
    if status not in ("confirmed", "missing", "conflicting"):
        raise ValueError(f"Unknown evidence status for {axis}: {status}")
    if status != "confirmed" or "/risk_scores/" + axis not in evidence_paths:
        return None
    anchors = observation["anchors"]
    if not isinstance(anchors, list) or any(a not in ANCHORS[axis] for a in anchors):
        raise ValueError(f"Invalid rubric term for {axis}")
    return max((ANCHORS[axis].index(a) + 1 for a in anchors), default=None)


def assess(case):
    record = dict(case["metadata"])
    schema = json.loads((HERE / "claim_schema.json").read_text(encoding="utf-8"))
    generated = {"dividend", "transfer", "risk_scores", "primary_claim", "review", "schema_version", "evidence"}
    if record.keys() != set(schema["required"]) - generated:
        raise ValueError("Metadata fields do not match the v1.0 input fields")
    for key in record:
        spec = schema["properties"][key]
        if spec["type"] == "string" and (not isinstance(record[key], str) or not record[key].strip()):
            raise ValueError(f"Expected a non-empty string for {key}")
        if "enum" in spec and record[key] not in spec["enum"]:
            raise ValueError(f"Unsupported metadata value for {key}")
    date.fromisoformat(record["as_of"])
    laws = record["governing_laws"]
    if not isinstance(laws, list) or not laws or any(not isinstance(x, str) or not x.strip() for x in laws) or len(set(laws)) != len(laws):
        raise ValueError("governing_laws must list distinct nonempty labels")

    clauses = case["evidence"]
    if not isinstance(clauses, list) or not clauses:
        raise ValueError("Provide at least one evidence or source-gap entry")
    allowed_paths = {"/" + k for k in schema["required"]} | {"/risk_scores/" + a for a in ANCHORS}
    evidence_paths = set()
    for clause in clauses:
        if set(clause) != {"ref", "terms", "supports"} or not isinstance(clause["ref"], str) or not clause["ref"].strip() or not isinstance(clause["terms"], str) or not clause["terms"].strip():
            raise ValueError("Each clause needs its reference, text and supported field paths")
        paths = clause["supports"]
        if not isinstance(paths, list) or not paths or any(p not in allowed_paths for p in paths) or len(set(paths)) != len(paths):
            raise ValueError(f"Invalid evidence paths for {clause['ref']}")
        evidence_paths.update(paths)

    primary = classify(case["holder_facts"])
    if "/primary_claim" not in evidence_paths:
        primary = "unresolved"
    terms = case["rubric_terms"]
    if set(terms) - ANCHORS.keys():
        raise ValueError("Unknown rubric dimension")
    scores = {axis: grade(axis, terms.get(axis), evidence_paths) for axis in ANCHORS}
    for axis in ("dividend", "transfer"):
        score = scores[axis]
        record[axis] = ANCHORS[axis][score - 1] if score else "unknown"
    escalate = primary == "unresolved" or any(s in (None, 3) for s in scores.values())
    record.update(primary_claim=primary, risk_scores=scores, review="escalate" if escalate else "standard_review",
                  evidence=clauses, schema_version="1.0")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, nargs="?", default=HERE / "note_h_input.json")
    args = parser.parse_args()
    try:
        result = assess(json.loads(args.case.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Invalid assessment input: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
