# Recorded validation — Autonomous Software Engineering Team

## Offline tests

35 automated tests passed on the local Windows laptop. They cover:
- AST policy restrictions, no arbitrary code calls, numeric/container/string bounds, loop and structural limits, cyclic structures, safe comparison traces, runtime failure reporting, input isolation.
- Original failing-ticket checks, manager/retry routing, concrete debugger feedback, single-agent comparison, independently verified QA cases, rejection of incorrect/overlapping QA cases.
- Reviewer counterexample verification, real correction of an additional simulated public counterexample, discarded unsupported counterexamples, required review gate, and no held-out values in agent payloads.
- Safe candidate export, manifest tamper checks, path traversal rejection, and real Streamlit dashboard entrypoint plus saved history rendering.

The offline suite uses fake structured model responses for control behavior. It does not count mock model behavior as live inference.

## Real local inference and benchmarks

The pinned Qwen2.5-Coder-1.5B Q4_K_M checkpoint was hash verified. An actual structured-code smoke call successfully returned a Python add function. Real agent-team runs then exercised all role types and saved per-role traces. Benchmark tests are original educational function-repair tasks, not SWE-bench or a claim of state-of-the-art performance.

### Exploratory v1 comparison

Six previously unused challenge tickets (chunks, stock, longest, rle, intervals, moving-average). Bracket balancing had already been used as a development ticket and was excluded. Each workflow used the same frozen held-out cases and the same model; no agent received those labels.

| Workflow | Fully solved tickets | Held-out cases passed | Model calls | Total workflow time |
| --- | ---: | ---: | ---: | ---: |
| One-shot developer | 5/6 | 24/29 (82.76%) | 6 | 14.392 seconds |
| Orchestrated team | 5/6 | 26/29 (89.66%) | 29 | 34.595 seconds |

Both solved five tickets. Interval coverage failed in both workflows; retries raised the team from zero to two correct held-out interval cases. The initial reviewer sometimes produced contradictory prose, which motivated the structured counterexample review. The old results are preserved rather than rewritten. Benchmark file: benchmark_summary_f6f452533b654d62bc39af34f35f2d89.json.

### Fresh v1.1 validation

Three additional distinct tasks added after the reviewer improvement (rotate, pairs, ranges), with new held-out cases. The team solved range compression, which failed with the one-shot baseline; both failed the query-pair parser. Reviewer suggestions that lacked an independently verified counterexample were discarded as advisory and never overrode the objective test evidence.

| Workflow | Fully solved tickets | Held-out cases passed | Model calls | Total workflow time |
| --- | ---: | ---: | ---: | ---: |
| One-shot developer | 1/3 | 7/14 (50.00%) | 3 | 6.468 seconds |
| Orchestrated team | 2/3 | 10/14 (71.43%) | 17 | 23.672 seconds |

Benchmark file: benchmark_summary_5014c2a9a3a344b8980f86ed368439b4.json. Time excludes initial local model server startup and checkpoint hash verification. Team mode has extra inference and verification, so this is not a compute-matched speedup. The two benchmark suites are distinct and should not be pooled as a single final independent benchmark across source changes. Each saved run records the exact source signatures available at export.

### Known limitations

- Bracket repair did not pass all tests after three attempts, and the parsing/interval cases did not fully pass. The system reported these failures rather than accepting the generated code.
- The small model sometimes emits an invalid additional test, truncates a response or repeats a flawed implementation. The system constrains and logs such failures. No improvement guarantee.
- The interpreter supports only small bounded pure functions, not arbitrary repositories, native code execution, web automation or production deployment.
- Final robustness checks for runtime exceptions and nested oracle equality were added after the v1.1 benchmark. The previously measured benchmark reports retain their own source digests; these later safety changes are verified by the final offline tests.

No new paid model, API, GPU rental or hosting service was used. The dashboard listens on the user's laptop at localhost only.


Final exact-source smoke: the custom clamp function passed 3/3 public and 3/3 held-out cases using 4 real local model calls; run a71dce3260724278b941aa2749f5c14f. Custom QA had no independent oracle and its suggestion was not accepted as a verified test. All 22 saved run manifests were verified, including candidate source integrity for the final release. The actual Streamlit history and benchmark pages rendered successfully, dashboard health on port 8504 returned ok, and GPU memory was released after inference.

