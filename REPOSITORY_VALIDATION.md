# Repository repair validation — 27 December 2026

## Automated infrastructure checks

57 automated checks passed (35 original function-mode checks; 21 new repo-mode
checks and one new dashboard check). Local app health returned OK on port 8504.
All 28 repository run integrity manifests present at the time of the check
matched report and patch SHA-256.

Actual local Docker container sanity test passed. Four separate isolation checks
passed: non-root UID, read-only source, no default network route, no Docker
socket. The official Python image is pinned by digest. This is configuration
verification, not a claim of perfect security.

## Measured AI quality

The early repository phases were weak. Do not discard or hide failures.

- Initial whole-repository output: single and team both 0/3 development tasks
  fully solved (invoice, inventory, grades).
- Filewise and raw-prompt revisions still solved 0/3 development tasks fully.
- Fresh, distinct function-routed evaluation (shifts, units, words), BEFORE the
  deterministic mutation fallback: team passed public tests on 1/3, single on
  0/3. Neither fully solved a task. Team passed 4/10 held-out cases and single
  passed 2/10. Team used 25 model calls versus single's 3; not compute-matched.
- Reused arithmetic demonstration: the model-only attempt failed, including
  0/3 hidden checks. After adding bounded test-guided operator mutation, team
  produced a two-file patch, passed all 3 public and 3 held-out checks, passed
  Git patch round-trip verification, and original committed snapshot and source
  were unchanged. This used 5 actual local-model calls and 8 mutation trials.
  Because this fixture was previously used, this is an educational
  demonstration, not independent evidence of general improvement.
  Verified report: repo_runs/run-88748e6983c64f468ebecde6db042aa3.

## Scope

Repository-mode infrastructure works. General arbitrary software-repair quality
is not established: the existing local 1.5B model remains a constraint.
The deterministic fallback helps narrow operator errors and is not general
program synthesis. No paid service, no remote inference and no additional model
download was used. The attempted larger local model download was cancelled at
the user's request and the partial file removed.

Hugging Face hosted Qwen3-Coder-480B-A35B-Instruct is a strong potential
upgrade, but live provider metadata and pricing show this is paid inference.
The optional hosted adapter is disabled. No external provider received code.

## Final hybrid narrow-scope fresh comparison

A new, previously unused two-file eligibility/award task was evaluated with the
final hybrid workflow. Three public tests and four separate hidden tests were
used; frozen candidates were scored after the model and mutation loop stopped.

- Single developer: public fail, 2/4 held-out, one model call.
- Hybrid team: all 3 public and all 4 hidden tests passed; 5 real model calls,
  6 deterministic mutation trials, both existing source files changed.
- Both patches round-tripped through Git, and original repository HEAD/content
  remained unchanged. Final successful run:
  repo_runs/run-05850afafb5a416eadcbc096102257e2.
- Final source hashes match the actual implementation at verification time.
- 32 repository reports/patch manifests now verified.

This is one fresh narrow task, not a claim of general-world accuracy. The
development and prior fresh broad-task failures remain recorded. The hybrid
team uses more model calls and test executions than the single baseline.

## Approved Qwen3 4B upgrade — 27 December 2026, 23:10 IST

Following explicit user approval, the official 2,497,280,256-byte
Qwen3-4B-Q4_K_M GGUF was downloaded to D:\AI-Scientist-Runtime from
https://huggingface.co/Qwen/Qwen3-4B-GGUF at revision
bc640142c66e1fdd12af0bd68f40445458f3869b. Its SHA-256 matched
7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5.
Apache-2.0. Actual local structured-output smoke test returned 51 for 17*3;
RTX 2050 showed 3264 MiB/4096 MiB used while the model ran.

### Initial three-task model comparison (pre-adapter hardening)
The original 1.5B model passed 6/12 held-out cases and fully solved 0/3.
The initial 4B adapter passed 3/12 and solved 0/3. Invalid generated syntax
and overbroad output were important observed failure modes. These failures
remain in saved run reports and were NOT discarded.

The adapter was hardened with direct function-code output, strict AST/signature
validation, explicit syntax and runtime failure feedback, and adjacent
comparison-operator mutation priority. On one reused shipping task, the
4B model repaired both files and passed all 4 hidden cases with 5 model
calls; another reused text task still failed. Reused fixtures are development
evidence, not an independent final measurement.

### Final paired comparison (two new tasks; equal repair budgets)
Both models used the same hybrid controller, two rounds, same public tests,
same held-out cases, and bounded mutation fallback. The repaired model
outputs were frozen before hidden tests ran. Comparison source hashes
matched the actual benchmark implementation at verification.

| Model | Fully solved | Hidden cases | Public outcomes |
|---|---:|---:|---|
| Qwen2.5-Coder 1.5B | 0/2 | 5/8 | 0/2 |
| Qwen3 4B | 1/2 | 6/8 | 1/2 |

4B fully solved the new billable-minutes task: 2 public and 4 hidden
checks, 5 model calls, no mutation trials. It failed the other task.
1.5B was stronger on the email-domain hidden tests but failed its public
tests. The sample is small and authored; it does not establish general
coding superiority. 4B is the chosen default because it fully solved
one new task and had the higher held-out case count. 1.5B remains selectable.

Final comparison file: repo_runs/model-comparison-final-1798393155.json
Successful final 4B run: repo_runs/run-e258b6bfde034871bca9b5d30d1046ad
Final 61 automated checks passed. 44 saved repository report/patch manifests
were verified. No paid service or hosted API used. Model weights remain on
D: and are not committed or uploaded. The prior notice about cancelled
download describes the earlier phase; the user later approved this one.

## External program-repair release evaluation (28 December 2026)

The project was evaluated on six preselected non-graph Python programs from
QuixBugs (https://github.com/jkoppel/QuixBugs, MIT-licensed upstream repository,
commit 4257f44b0ff1181dedaedee6a447e133219fcebf). The upstream legal notes
are retained in the separately fetched research checkout, which is ignored
by Git. No upstream programs or case data are redistributed in the project.
All six buggy original programs failed their public baseline and all six
published reference implementations passed their full test suites in the
local Docker runner. The 55 official cases were partitioned into 18 public
and 37 held-out cases; every model got the same per-task split.

| Workflow | Fully solved | Held-out cases | Model calls | Public runner calls |
|---|---:|---:|---:|---:|
| Iterative developer + mutation fallback | 5/6 | 35/37 | 9 | 30 |
| Multi-agent team + same mutation fallback | 4/6 | 34/37 | 31 | 42 |

Both used Qwen3-4B with two developer rounds maximum and the same
deterministic test-guided mutation budget. The team had additional
manager/QA/debugger/reviewer role calls (thus inference compute was not
matched). All 12 candidate patches passed Git round-trip verification.
Observed task time totaled 101.19 seconds for the iterative developer and
202.47 seconds for the team, excluding model startup; hardware load can
vary, so this is not a controlled latency superiority claim. The 12
report and patch manifests and implementation source hashes were verified
at benchmark completion, before optional UI changes.

Failure details: longest increasing subsequence passed public tests but
failed two of nine held-out cases in both modes; the team also failed the
GCD task, which the iterative developer fixed. All other chosen tasks were
fully solved by both modes. The benchmark is explicitly a six-task
subset of the 40-program suite and held-out from prompts, not proof of
absence from model pretraining, a full leaderboard result, or arbitrary
real-world repository automation. We did not tune or rerun on the held-out
results. This is stronger evidence than the earlier authored examples but
still narrow.

Engineering decision: the iterative developer is now the recommended
repository repair default with equal per-file repair/fallback design. The
team remains a selectable experimental workflow and the one-shot developer
remains available. More agents did not improve this sample. The lesson is
to evaluate architectural complexity rather than assume its value.

See EXTERNAL_BENCHMARK_RESULTS.json for per-task counts and reproducible
benchmark metadata; repo_mode/quixbugs_benchmark.py is the runner.

Final release checks: 66 automated tests passed on the actual source,
and the same 66 passed from a source-only temporary copy containing no
saved runs, generated repos, external dataset checkout or model weights.
The copied dashboard recreated the built-in arithmetic repository. This
was a clean source copy using the laptop's installed dependencies, not an
independent fresh machine installation. Real Streamlit AppTest of the
recommended workflow made two local model calls, proposed a two-file
patch, and passed its public tests. Site health on loopback port 8504
returned OK. Historical repository report/patch hashes were verified.
No paid inference or new model checkpoint was needed.
