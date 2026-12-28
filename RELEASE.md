# Reproduce the local engineering workbench

This is a bounded program-repair research and education project, not a
production coding service. Both modes run free local models, and the user
reviews proposed source changes.

## Prerequisites

- Windows with Python 3.12, Git, a compatible NVIDIA/Vulkan GPU and drivers.
- Run `py -3.12 -m pip install -r requirements.txt` in a suitable environment.
- The function mode uses llama.cpp Windows Vulkan release b6327 and the
  Qwen2.5-Coder-1.5B-Instruct Q4_K_M checkpoint (Apache-2.0).
- Repository mode also supports Qwen3-4B Q4_K_M (Apache-2.0), and requires
  Docker Desktop with a local Linux engine. The pinned official Python image
  must be present. There is no host-native execution fallback.

## Runtime file layout

Default runtime directory: D:\AI-Scientist-Runtime. Override by setting
`$env:AI_ENGINEERING_RUNTIME = 'C:\path\to\runtime'` in PowerShell before launch.
The folder contains:

- llama\llama-server.exe and corresponding release libraries from
  https://github.com/ggml-org/llama.cpp/releases/tag/b6327
- qwen2.5-coder-1.5b-instruct-q4_k_m.gguf, official revision
  f86cb2c1fa58255f8052cc32aeede1b7482d4361, from
  https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF
- optional Qwen3-4B-Q4_K_M.gguf, official revision
  bc640142c66e1fdd12af0bd68f40445458f3869b, from
  https://huggingface.co/Qwen/Qwen3-4B-GGUF

SHA-256 values are pinned in local_coder.py and repo_mode/qwen3_coder.py;
startup rejects mismatched weights. The weights, runtime, private reports, and
generated example repositories are intentionally excluded from source control.

For repository repair, start Docker Desktop and pull the official pinned image:
```powershell
docker pull python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
```
No image is pulled automatically by the runner. The function mode does not need
Docker.

## Setup and test

```powershell
py -3.12 -m setup_examples
py -3.12 -B -m unittest discover -v
py -3.12 -m streamlit run team_app.py --server.address 127.0.0.1 --server.port 8504 --server.headless true --browser.gatherUsageStats false
```

Open http://127.0.0.1:8504. Repository mode reads a trusted, small committed Git
HEAD snapshot containing unittest tests/ and proposes a patch. Built-in demos
can be created from clean source; setup does not overwrite existing repositories.
A human must inspect and apply the patch manually. The Docker execution
configuration is not an audited perfect sandbox; do not supply malicious code.

## External benchmark

For research-only local evaluation, fetch the public upstream QuixBugs
repository into external_benchmarks/QuixBugs (ignored by Git):
```powershell
git clone https://github.com/jkoppel/QuixBugs.git external_benchmarks/QuixBugs
git -C external_benchmarks/QuixBugs checkout 4257f44b0ff1181dedaedee6a447e133219fcebf
py -3.12 -m repo_mode.quixbugs_benchmark --model 4b --attempts 2
```

The benchmark is an explicitly selected subset of six published non-graph
algorithm repair challenges, not all 40 QuixBugs programs and not arbitrary
software tickets. See https://github.com/jkoppel/QuixBugs for its MIT license,
citation, and historical legal notes. No upstream code or dataset is copied
into the project source release. The benchmark has public inputs and known
reference outputs; held-out cases are withheld from our model prompts, not
guaranteed to be unseen in model pretraining. Results are not comparable to
a full benchmark leaderboard. The system verifies references and defective
baselines in the Docker runner before measuring patches.

Each workflow receives identical public cases, developer round limits and
the same deterministic test-guided mutation fallback. The team also uses
manager, QA, debugger and reviewer calls; overall inference compute is not
matched. The benchmark reports calls, runner executions and wall times as well
as solved tasks. Frozen patches are held-out scored once, with no additional
agent calls after scoring. See REPOSITORY_VALIDATION.md and release benchmark
summary for recorded observations and limitations.

## Release checklist

Source and reproducibility docs; clean-copy unit + Streamlit tests; local
loopback health; actual Docker execution; integrity-checked results; explicit
performance failures and licensing references. No auto-application or online
repository publication; any public release is reviewed before pushing.
