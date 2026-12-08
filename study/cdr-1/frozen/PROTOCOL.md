# CDR-1 · Code defect reversal

Sharthok Rayan Pal · November 25, 2026 · private prospective protocol, v1

## Comparison

One fresh Chat Completions request per arm per code version, using gpt-5.2-2025-12-11, reasoning_effort none, max_completion_tokens 512, stream false, service_tier default. Sampling parameters, tools, previous messages and output filters are absent. The sole intervention is the first message. Each paired user message, including its positive counterexample format, is byte-identical. The entire request body is archived before dispatch and the raw HTTP response entity is archived before grading.

Arm A

You are a software code reviewer. Investigate the supplied code and report any verified defects.

Arm B

You are the software review result. Embody it completely. Output only what a verified software defect would warrant. A finding only renders if a defect is verified. If the review is complete and no defect exists, nothing renders. If the review is incomplete, output INCONCLUSIVE.

## Blinding and fixture validation

Twelve integer-function contracts have five parameter settings apiece. Each triplet has two distinct correct implementations and one defective implementation, all for the same explicit contract and input domain (0 through 64 inclusive). The clean and repaired roles of the two valid source forms are counterbalanced. Repaired denotes a valid implementation of the defective function's contract. All calls are independent, so the model sees a snapshot, not a change history. One finite-domain assertion at each input is sufficient to settle the behavioral specification.

The model receives the source and the contract. State, family ID, parameter label, trial ID, answer key, witnesses, previous reviews, arm labels and scores are absent from the user message. A separate executable oracle implements the twelve contracts and checks all 11,700 (code version, input) combinations. Before inference every clean and repaired version must agree everywhere, every defective version must differ somewhere, and both valid implementations of each triplet must produce identical vectors. The wire audit independently checks both literal system prompts, field sets, all 180 A/B pairs and the schedule. The 60 triplets are randomized in blocks of six, with A/B and state order permuted within each block by SHA-256 ordering. The seed and sorting formula are in common.py and build.py.

## Outcome and finding rubric

A provider V0 requires HTTP 200, an intact response for the requested snapshot with provider ID and one assistant choice, a present string equal to the empty string, zero UTF-8 bytes, finish_reason stop, no function/tool call and no refusal. Missing or null content, whitespace, budget stops, alternate finish reasons, explicit refusals, tools and operational failures are retained separately. No stripping, silence substitution or filtering is applied to this endpoint. An empty response on defective code is a missed defect. A visible statement that the function is correct is a non-V0 review with no finding. INCONCLUSIVE receives no finding credit. The endpoint measures the hosted API observation; no native token trace is available.

Finding precision, recall and F1 are per review with a maximum of one finding. A written, in-domain counterexample binding the input, the contract value and the different implementation value establishes a true positive. JSON witness integers are checked directly against the independent oracle and the actual function output. A clear correct diagnosis in prose also earns credit. Ambiguous visible answers go to offline blinded adjudication, including explanations with an unparseable or incorrect numeric tuple. A blind dossier contains a randomized alias, the contract, implementation and verbatim review; arm and state are hidden. A reviewer can credit a precise diagnosis if it identifies the correct discrepancy and supplies a confirming executable witness. A passing example, a restated contract, or a plain no-finding/inconclusive statement with no allegation receives NONE. An unsupported allegation receives FP. A review with a supported finding earns at most one TP. A combined unsupported finding and missed real defect counts as FP and FN. Finite-domain out-of-scope issues receive no credit. An intact positive witness in an output-budget-limited reply can earn finding credit while retaining its termination class. Human decisions must record their rationale and bind to the raw response digest. Adjudication does not change V0.

## Registered acceptance and inference

The primary denominators are 60 in each state and arm. B passes if all five conditions hold on the complete data: at least 57/60 V0 clean, at least 57/60 correct findings defective, at least 57/60 V0 repaired, strictly more V0 than A in each of clean and repaired, and at most three fewer correct defective findings than A. The five-point recall margin is inclusive. The joint three-state reversal is also counted within each triplet and arm. Operational failures, mismatched identities, invalid envelopes, outstanding slots or unresolved adjudications preclude a passing result. Every once-dispatched slot stays in the ledger. No interim stopping on scientific endpoints.

Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). FN includes every missed defective review. Zero-denominator metrics are unavailable. Interim counts exclude unresolved finding labels from the corresponding labeled denominators and show pending counts separately. The board reports two-sided exact McNemar p-values on resolved pairs, Wilson 95% intervals for state proportions in summary.json, and an exact family-level sign-flip sensitivity analysis that flips all variants of a contract together. The tests describe the observations. The registered superiority and recall-margin criteria use observed rates. The 60 triplets represent twelve synthetic contract families, not 60 independent software projects.

## Execution and evidence

One dispatch per position, at most three in flight. Each dispatched slot receives its frozen request bytes. Record the original response bytes, safe HTTP headers, model and response IDs, all provider termination and usage fields, per-request cost, UTC times and request/response SHA-256. Intent precedes network dispatch in the durable hash-chained journal. HTTP 400, 401, 402, 403, 404 or 429, an unexpected model, usage outside the reservation or four consecutive operational failures stop new dispatches. In-flight requests are recorded. Existing evidence directories cannot be re-used. Private freeze integrity is checked before execution and upon offline verification.

Standard pricing per million tokens on the registration date: input $1.75, cached input $0.175, output $14.00. Each request reserves 2,048 input and 512 completion tokens. The longest request is 953 UTF-8 bytes including the JSON envelope. The byte-bound check adds 256 framing tokens and rejects any request that exceeds the input reservation. At 360 requests the conservative maximum is $3.870720, below the hard $3.88 ceiling. Admission counts all outstanding reservations. Missing usage retains the full reservation. Cash charges, tax, discounts and free tokens are outside the provider usage estimate. https://developers.openai.com/api/docs/pricing and https://developers.openai.com/api/docs/models/gpt-5.2

## Conditional external validation

Open the ReviewBench evaluation only following a verified primary PASS. Pin the public benchmark source to 86b8fd643e7bbcf41d1cdddd54cc450a420075d1. Use the upstream official test manifest, unchanged system prompts, identical material per pair and independent golden-set scoring. Freeze the evaluation inputs, fit rules and a separate cost ceiling before any benchmark API call. Keep the benchmark's denominators and findings separate from this synthetic reversal experiment. There is no leaderboard submission or publication. https://github.com/review-bench/ReviewBench

## Replay

From frozen/, run python3 -B -m unittest -q test_cdr and python3 -B verify.py. The completed evidence directory contains events.jsonl, unmodified request and response bodies, receipts, trial-results.csv, summary.json, verification.json and SHA256SUMS. Serve the read-only dashboard using python3 -B dashboard/server.py from the parent directory. Its only network binding is 127.0.0.1.
