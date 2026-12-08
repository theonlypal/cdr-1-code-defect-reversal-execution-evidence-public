# CDR-1 code defect reversal

This disclosure preserves all 360 scheduled slots, 360 frozen request bodies, 180 independently checked pairs of blinded code fixtures, 162 dispatched request and response body pairs, evaluator labels, per-call timestamps, provider identifiers, generation settings and token usage. The requested model was `gpt-5.2-2025-12-11`. All 161 successful responses returned that identifier. One request returned HTTP 400 and 198 slots remained unattempted. The registered study status is **INCOMPLETE**.

The ordinary arm achieved the three-state criterion on 0 of 26 complete paired triplets. The condition-directed arm achieved it on 13 of 26. The frozen oracle checks all 11,700 code-version/input combinations. Individual paired results are in `results.json`.

## Inspect the evidence

The exact prompts, arm assignments, fixtures, schedule, answer key and protocol are in `study/cdr-1/frozen/`. The historical filename `private-key.json` denotes the fixture answer key. For each dispatched trial, `study/cdr-1/evidence/trials/<trial>/` contains the original `request.bin`, original `response.bin` and its disclosure receipt. The complete result table and registered verdict are under `study/cdr-1/evidence/`.

Two account quota header values were removed wherever present. The public receipt chain and its dependent hashes were recomputed. `original-commitments.json` maps each private source member to its original digest and the corresponding public digest. `original-chain.json` preserves every original event hash, as well as its public counterpart. The public verifier reconstructs the restricted event chain using the original receipt commitments. It also runs the frozen verification code against the public evidence. The private source commit and archive commitment are recorded in `provenance.json`.

## Verify offline

Use Python 3.11 or later inside the checkout or unpacked release archive.

```sh
shasum -a 256 -c SHA256SUMS
python3 -B verify.py
```

[Companion publication](https://doi.org/10.5281/zenodo.24549877)
