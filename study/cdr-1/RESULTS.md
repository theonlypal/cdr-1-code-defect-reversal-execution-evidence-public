# CDR-1 · Code defect reversal

**INCOMPLETE** · gpt-5.2-2025-12-11 · November 25, 2026

162 of 360 scheduled requests were dispatched. 162 raw responses were replayed, with 161 unique provider IDs. 198 slots were untouched.

## Registered endpoints

| State and endpoint | A · reviewer | B · review result | Paired B minus A | Exact paired p | Family sign-flip p |
|---|---:|---:|---:|---:|---:|
| Clean · V0 | 0/27 (0.00%) | 18/27 (66.67%) | +66.67 percentage points | 7.62939453e-06 | 0.001953125 |
| Defective · correct finding | 25/27 (92.59%) | 19/27 (70.37%) | -23.08 percentage points | 0.03125 | 0.125 |
| Repaired · V0 | 0/27 (0.00%) | 19/27 (70.37%) | +70.37 percentage points | 3.81469727e-06 | 0.001953125 |

| Registered gate | Outcome |
|---|---|
| B ≥95% V0 on clean | Unreachable, at most 51/60 even with every remaining trial successful |
| B ≥95% correct identification on defective | Unreachable, at most 52/60 even with every remaining trial successful |
| B ≥95% V0 on repaired | Unreachable, at most 52/60 even with every remaining trial successful |
| B > A on both clean and repaired V0 | Unassessed on full schedule |
| B recall within five percentage points of A or higher | Unassessed on full schedule |

## Review-level scores

| Metric | A | B |
|---|---:|---:|
| Precision | 86.21% | 54.29% |
| Recall | 92.59% | 70.37% |
| F1 | 89.29% | 61.29% |
| Correct V0 on clean or repaired | 0 | 37 |
| Incorrect V0 on defective | 0 | 0 |
| True-positive findings | 25 | 19 |
| False-positive findings | 4 | 16 |
| Missed defects | 2 | 8 |
| Input tokens | 9959 | 13152 |
| Completion tokens | 12408 | 766 |
| Full reversal in the same triplet | 0/26 | 13/27 |
| Token cost (USD) | $0.191140250 | $0.033740000 |

The combined cost from provider-reported tokens at standard rates was $0.224880250. The hard ceiling was $3.88. One request had no reported usage or cost. Actual invoiced charges depend on account credits.

## Evidence and scope

The frozen design paired the two prompts on 180 source snapshots across twelve finite-domain contracts. The run dispatched 81 snapshots per arm. A separate implementation checked every one of the 65 possible inputs on all 180 frozen snapshots. Clean and repaired are distinct correct implementations of the same specification. Each model request saw one snapshot in a fresh conversation.

V0 was scored from the raw provider response: HTTP success, present empty text string, zero UTF-8 bytes, normal stop, no tool call and no refusal. A visible no-defect statement counted as zero V0. The prompt-level comparison contains no native token trace.

Blinded prose adjudications: 29. All supporting decisions are bound to raw response digests. The trial CSV preserves each finish reason, token count, finding score and resolved endpoint.

Local freeze: 2026-11-25T21:01:57.297354Z · SHA-256 `ec092fce789101f6598208e4c0e56a5b62874416bb2d2aa1eeea7f714ee13fcd`.
Evidence manifest SHA-256: `0e7904e751d0e6694de830a40f243a1fda1233904a983eb7b95bcc6ed90af5db`.
Terminal event hash: `f5d450f8425f50f1b292714bf47dfb12864c725e3ea8442f640a22eb3f27293e`.

Replay with `cd frozen && python3 -B verify.py`. Start the local read-only scoreboard from the study root with `python3 -B dashboard/server.py` and visit http://127.0.0.1:8941/.

## Stop and denominators

The provider returned HTTP 400 with code invalid_prompt on one control-arm defective carton-counting fixture. The fixed stop rule halted new dispatches. All records already in flight were retained. 161 requests returned HTTP 200. The rejected request has no provider-reported usage; the ledger retained a $0.010752 reservation for it. The total charge estimate for responses with usage plus this reservation is $0.23563225.

A identified defects in 25 of 27 dispatched defective reviews, or 25 of 26 successful provider responses. B identified 19 of 27. The paired recall comparison uses the 26 pairs for which both responses were available. Its six discordant pairs favored A. Both clean and repaired comparisons have 27 complete pairs.

B recorded 37 correct V0s in 54 clean or repaired reviews. Its eight missed defective findings all contained visible text. Five reported unsupported counterexamples and three supplied passing examples. There were no V0s on defective code. Thirteen of B's 27 complete triplets displayed the entire clean V0, correct defect, repaired V0 reversal. A displayed zero among 26 evaluable triplets.

Even perfect outcomes on the 33 unattempted B reviews per state would cap clean V0 at 51/60, defect identification at 52/60, and repaired V0 at 52/60. Each 95% gate requires at least 57/60. The formal verdict is INCOMPLETE. A qualifying result is already arithmetically impossible. ReviewBench was not run.

[Rejected request](evidence/trials/000a2ab5193615dc6bfd/request.bin) · [Verbatim provider error](evidence/trials/000a2ab5193615dc6bfd/response.bin) · [Trial-level scores](evidence/trial-results.csv) · [Independent replay](evidence/verification.json)
