# Repository repair mode (experimental)

This is the second workspace in Autonomous Software Engineering Team.
The original bounded function mode is unchanged.

## Run

Launch the existing dashboard at http://127.0.0.1:8504, choose **Repository repair**,
select a built-in repository or enter a trusted committed Git repository path,
describe the required change, and check the authorization box. The system
reads Git HEAD (not uncommitted working changes), proposes code to repair up to
four existing Python files, executes standard-library unittest tests in an
isolated local Docker container, and exports a verified Git patch and report.
No patches are automatically applied to the original working tree.

Repository mode now defaults to Qwen3-4B Q4_K_M, selected after a paired
held-out comparison. The approved 2,497,280,256-byte Apache-2.0 checkpoint
is downloaded from https://huggingface.co/Qwen/Qwen3-4B-GGUF at revision
bc640142c66e1fdd12af0bd68f40445458f3869b and SHA-256
7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5.
Both model adapters verify their hashes before inference. Original
Qwen2.5-Coder-1.5B-Instruct Q4_K_M remains selectable and is used for the
original function mode. It comes from
https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF (Apache-2.0).

Docker Desktop was already installed on the laptop. The project uses the
official Python 3.12 slim Linux image pinned as:
python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76.
The test runner never pulls an image automatically. It refuses unavailable or
non-local Docker and never falls back to executing generated Python on the host.
It uses no network, non-root user, read-only root and repository copy,
memory/CPU/process/log/time bounds, stripped capabilities and no Docker socket.

## Agent workflow

Manager plans, QA gives edge-case advice, developer repairs existing files,
debugger reviews concrete public failures, reviewer gives advisory feedback.
For suitable single-function modules, the controller uses the proven
function-focused prompt while preserving imports and the signature; otherwise
it requests full-file replacements. Candidates are retained by observed public
test score. When the model cannot repair the code, a deterministic search
tries bounded arithmetic and comparison operator mutations (up to 20 trials),
retaining only improvements on public tests. This is a narrow, disclosed
repair technique rather than a larger model or general code generation. The actual patch is checked and round-tripped with Git on a
temporary copy. The user can download and review a proposed patch; source
remains untouched. Memory is scoped to the committed Git hash, using past
verified reports and task summaries. It does not train or fine-tune the model.

## Real-world limits

This is an experimental small Python repository repair system, not a
general-purpose autonomous SWE agent. The small local 1.5B model is weak at
multi-file reasoning. Initial benchmarks failed to solve any of the three
development repositories. Successful infrastructure tests do not prove AI
repair quality. The final evaluation evidence is in REPOSITORY_VALIDATION.md.
Standard-library unittest projects with committed small UTF-8 source files
are supported. File creation, package installation, arbitrary languages,
untrusted repositories, and automatically merging changes are outside scope.
The isolation configuration passed actual checks, but a container is not an
absolute security boundary. Do not run malicious repositories. A generated
candidate might interfere with its own test environment, so passing tests do
not alone prove correctness. Review all changes.

Reports and patches may contain source code and test details. They are kept
locally in ignored repo_runs/. Private source and tokens must not be published.
Suspicious filenames are skipped but embedded secrets cannot be detected fully.

## Optional Hugging Face provider

The user first cancelled the 4B download and later explicitly approved it.
The verified 4B checkpoint is now installed. No paid service was used. Hugging Face hosted Qwen3-Coder-480B-A35B-Instruct via
DeepInfra is available with structured outputs and Apache-2.0 model license:
https://huggingface.co/Qwen/Qwen3-Coder-480B-A35B-Instruct.
Hugging Face's current pricing requires free accounts to purchase compute
credits (https://huggingface.co/docs/inference-providers/en/pricing).
The optional hosted adapter is NOT enabled or called. It requires separate
authorization for billing and sending repository content to the provider,
plus a privately configured HF_TOKEN. No token is stored in the project.

## Offline validation

From the project root:

    py -3.12 -m unittest -v test_team test_team_app repo_mode.test_repo_team test_repo_dashboard
    py -3.12 -m repo_mode.local_integration --benchmark
    py -3.12 -m repo_mode.local_integration --benchmark --fresh

The benchmark compares one-call developer with the higher-call team. The two
modes are not compute-matched. The independent test definitions are never
sent to agents; they are scored after freezing the candidate. These are
authored educational tasks, not real-world SWE-bench.

## Evidence-backed workflow choice

The external six-task QuixBugs subset showed iterative developer 5/6 fully solved (35/37 held-out) vs. multi-agent team 4/6 (34/37 held-out). Both had equal developer attempt budgets and bounded mutation fallback; the team made extra role calls. The recommended repository default is now iterative developer. The multi-agent mode and original one-shot developer remain selectable. See the root EXTERNAL_BENCHMARK_RESULTS.json and REPOSITORY_VALIDATION.md. To select iterative mode from the CLI, use --iterative.
