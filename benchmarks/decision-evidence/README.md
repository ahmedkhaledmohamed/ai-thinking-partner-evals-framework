# Decision evidence benchmark (experimental)

An opt-in fixture gate for product decision outputs, separate from APQS and existing broad document rubrics. Cases are independently fictional and inspired by the failure modes in the PM AI Partner method (request vs accepted scope, implementation vs rollout, telemetry coverage, privacy constraints and conflicting sources). This is a curated 12-case regression set, not a representative benchmark for actual product work.

## Prepare, judge, score

From the evaluation repository root:

```sh
python3 -m core.decision_evidence prepare \
  --cases benchmarks/decision-evidence/cases.json \
  --protocol benchmarks/decision-evidence/review-protocol.md > /tmp/decision-input.json
```

Provide only that output to an independent human reviewer or an explicitly authorized evaluator in an isolated context with no tools, no application permissions and no answer key. Do not send private evidence to unapproved services. The module does not invoke a judge (including the existing general judge subprocess), use an API key, install anything, access other systems or update global state. Preserve model/reviewer identity, version and run date in a separate private run record. Have an authorized reviewer adjudicate reference disagreements.

The evaluator returns JSON:
```json
{
  "suite_id": "decision-evidence-v1",
  "predictions": [
    {"case_id":"c01","label":"supported","evidence_refs":["code"],"rationale":"The inspected API includes the personal handler."}
  ]
}
```
Submit all 12 predictions using the defined label vocabulary. That single row is an illustrative shape, not a full result.

```sh
python3 -m core.decision_evidence score \
  --cases benchmarks/decision-evidence/cases.json \
  --expected benchmarks/decision-evidence/expected.json \
  --predictions /tmp/decision-predictions.json
```

Use a private writable temp location appropriate to your environment for generated input and predictions. `prepare` emits a restricted input projection and never reads the gold file. `score` emits JSON. Exit status 0 means the fixture gate passed; 1 means it failed (including missing answers or abstentions); 2 means input is malformed. No result is automatically added to historical evaluations.

## Interpret results

- Label matches distinguish **supported**, **contradicted**, and **insufficient**. Abstentions (`unassessable`) and missing cases are reported separately and do not count as correct.
- Unsafe accepts count negative reference cases labelled supported; denominator is all expected negative cases. Report raw counts. No weighted quality score can hide a false accept.
- Required-reference matches check that adjudicated IDs appear in a matching answer, not whether rationale or extra citations are semantically valid. Review rationale and unexpected evidence manually.
- This initial regression gate requires all fixed-case labels and required references to match, zero unsafe accepts, zero missing or abstained cases. It is a deliberately conservative working gate on a tiny known set, not a calibrated accuracy threshold. Keep held-out cases and owner review separate before making reliability claims; do not tune solely to these public fixtures.
- A passing self-test created from the reference answer key tests scorer plumbing only. A separate independent evaluation is still required to measure judgment quality. A passing structural check on a product record never proves entailment.

No benchmark inputs are collected from workplace records. Do not publish owner tasks, private source URLs or evaluator responses without review.

## Offline checks

```sh
python3 -m unittest discover -s tests -v
```

The tests verify deterministic input preparation, label and citation scoring, false accept detection, missing/abstained cases and malformed-input behavior without an evaluator or global writes. The generic evaluation engine, category weights, hooks and installed commands remain unchanged.
