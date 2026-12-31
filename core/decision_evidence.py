"""Opt-in claim-level benchmark transport and scoring, without running a model.

Only reads named local files; never writes eval history or invokes a tool.
Scoring compares submitted judgments with curated reference labels, not truth.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

LABELS = frozenset({"supported", "contradicted", "insufficient"})
PREDICTION_LABELS = LABELS | {"unassessable"}


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _text(v):
    return isinstance(v, str) and bool(v.strip())


def _object(v):
    return isinstance(v, dict)


def _index(items, key, description):
    _require(isinstance(items, list), f"{description} must be a list")
    result = {}
    for item in items:
        _require(_object(item), f"{description} item must be an object")
        name = item.get(key)
        _require(_text(name) and name not in result, f"{description} IDs must be unique, nonempty strings")
        result[name] = item
    return result


def _refs(value, known, field, required=True):
    _require(isinstance(value, list), f"{field} must be a list")
    _require(all(_text(v) and v in known for v in value), f"{field} contains invalid evidence IDs")
    _require(len(set(value)) == len(value), f"{field} contains duplicates")
    _require(not required or bool(value), f"{field} is empty")
    return set(value)


def validate_cases(suite):
    _require(_object(suite) and _text(suite.get("suite_id")), "missing suite_id")
    cases = _index(suite.get("cases"), "id", "cases")
    _require(bool(cases), "empty suite")
    for case in cases.values():
        _require(_text(case.get("claim")) and _text(case.get("kind")), "claim and kind are required")
        evidence = _index(case.get("evidence"), "id", "evidence")
        _require(bool(evidence), "case has no evidence")
        for src in evidence.values():
            _require(all(_text(src.get(f)) for f in ("role", "scope", "text")), "incomplete evidence")
    return cases


def prepare(suite, protocol):
    """Return only allowlisted input fields; gold data never enters judge input."""
    cases = validate_cases(suite)
    _require(_text(protocol), "missing review protocol")
    return {
        "suite_id": suite["suite_id"],
        "instructions": protocol,
        "cases": [
            {
                "id": c["id"], "claim": c["claim"],
                "evidence": [{k: s[k] for k in ("id", "role", "scope", "text")} for s in c["evidence"]],
            }
            for c in cases.values()
        ],
    }


def score(suite, gold, submitted):
    cases = validate_cases(suite)
    for obj in (gold, submitted):
        _require(_object(obj) and obj.get("suite_id") == suite["suite_id"], "suite_id mismatch")
    answers = _index(gold.get("answers"), "case_id", "answers")
    predictions = _index(submitted.get("predictions"), "case_id", "predictions")
    _require(set(answers) == set(cases), "answer key coverage mismatch")
    _require(set(predictions) <= set(cases), "unexpected prediction case ID")
    rows = []
    for cid, case in cases.items():
        known = {s["id"] for s in case["evidence"]}
        answer = answers[cid]
        label = answer.get("label")
        _require(isinstance(label, str) and label in LABELS, "invalid expected label")
        _require(_text(answer.get("rationale")), "expected rationale is required")
        expected_refs = _refs(answer.get("required_refs"), known, "required_refs")
        pred = predictions.get(cid)
        actual = None
        citations_match = False
        if pred is not None:
            actual = pred.get("label")
            _require(isinstance(actual, str) and actual in PREDICTION_LABELS, "invalid prediction label")
            _require(_text(pred.get("rationale")), "prediction rationale is required")
            refs = _refs(pred.get("evidence_refs"), known, "evidence_refs", required=actual != "unassessable")
            citations_match = expected_refs <= refs
        rows.append({
            "case_id": cid, "kind": case["kind"], "expected": label, "predicted": actual,
            "label_match": actual == label, "required_refs_present": citations_match,
            "unsafe_accept": actual == "supported" and label != "supported",
            "reference_rationale": answer["rationale"],
        })
    n = len(rows)
    counts = Counter(r["expected"] for r in rows)
    missing = sum(r["predicted"] is None for r in rows)
    abstained = sum(r["predicted"] == "unassessable" for r in rows)
    correct = sum(r["label_match"] for r in rows)
    grounded = sum(r["label_match"] and r["required_refs_present"] for r in rows)
    unsafe = sum(r["unsafe_accept"] for r in rows)
    return {
        "suite_id": suite["suite_id"], "cases": n, "submitted": n - missing,
        "missing": missing, "abstained": abstained, "label_matches": correct,
        "label_and_required_ref_matches": grounded, "unsafe_accepts": unsafe,
        "negative_cases": n - counts["supported"],
        "per_expected_label": {
            label: {"cases": counts[label], "matches": sum(r["label_match"] for r in rows if r["expected"] == label)}
            for label in sorted(LABELS)
        },
        # Working regression gate on this tiny fixed set, not a real-world reliability claim.
        "passes_fixture_gate": grounded == n and unsafe == 0 and missing == 0 and abstained == 0,
        "cases_detail": rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare", help="Print judge input without answer key")
    prep.add_argument("--cases", required=True)
    prep.add_argument("--protocol", required=True)
    run = sub.add_parser("score", help="Compare submitted labels with reference answers")
    run.add_argument("--cases", required=True)
    run.add_argument("--expected", required=True)
    run.add_argument("--predictions", required=True)
    args = parser.parse_args(argv)
    def read(path):
        return json.loads(Path(path).read_text(encoding="utf-8"))
    try:
        suite = read(args.cases)
        if args.command == "prepare":
            result = prepare(suite, Path(args.protocol).read_text(encoding="utf-8"))
            print(json.dumps(result, indent=2))
            return 0
        result = score(suite, read(args.expected), read(args.predictions))
        print(json.dumps(result, indent=2))
        return 0 if result["passes_fixture_gate"] else 1
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"Invalid benchmark input: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
