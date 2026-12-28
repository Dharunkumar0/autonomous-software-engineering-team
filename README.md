# Autonomous Software Engineering Team

A local multi-agent engineering workbench that repairs bounded Python functions, tests proposals, coordinates retries, reviews evidence and exports auditable source-code patches. It demonstrates a manager-worker architecture with specialized local AI role contexts rather than a single chatbot answer.

## Run on the original Windows laptop

    cd D:\AI-Projects\autonomous-software-engineering-team
    py -3.12 -m streamlit run team_app.py --server.address 127.0.0.1 --server.port 8504 --server.headless true --browser.gatherUsageStats false

Open http://127.0.0.1:8504 on the laptop. Select a built-in repair ticket or supply a custom bounded function requirement, existing source, public tests and at least three separate held-out cases. Use **Multi-agent team** for managed repair or **Single developer baseline** for a one-shot comparison.

The required Python packages are listed in requirements.txt. The existing laptop had Python 3.12, pandas and Streamlit. No new paid tool or cloud model service is used.

## Architecture

    User ticket and public acceptance tests
                |
        Manager (strategy and routing)
                |
        QA agent (proposes edge case)
                | independently verified oracle case
        Developer (complete function candidate)
                |
        Bounded AST interpreter + public tests
                |
        Debugger + Manager retry on failure
                |
        Reviewer proposes concrete counterexample
                | independent oracle and execution check
        Freeze candidate before held-out scoring
                |
        Test report, source text, unified diff, manifest

- agent_team.py is the main Python orchestrator. It enforces schema, permitted transitions, deadlines, maximum three attempts, and acceptance gates. It never accepts failed required tests just because a language model says the work is correct.
- local_coder.py runs the coding-specific Qwen model through a short-lived authenticated llama.cpp server bound to localhost. Each role sees its own structured prompt; the roles share the same model weights and run sequentially to fit laptop memory. No claim of simultaneous parallel agent inference.
- tickets.py supplies 13 original educational repair problems, trusted reference oracles, public cases and held-out cases, plus constrained custom user tickets. The held-out inputs and labels are not sent to any agent. For custom tickets no trusted oracle is available for new agent-generated tests, so such suggestions are not accepted as verified tests.
- safe_runner.py parses the proposed function into an abstract syntax tree and interprets a deliberately small pure-function language. It never calls native eval/exec or executes generated source in a shell or subprocess. No imports, arbitrary tool calls, reflection, file/network access, nested functions, classes, or unrestricted Python are permitted. Steps, input values, code size and intermediate containers are bounded. This is a capability-limited educational interpreter, not an audited general Python sandbox.
- team_app.py displays the ticket, public tests, agent execution trace, each repair attempt, held-out aggregate, review evidence, benchmark results and integrity-checked downloads.
- Each successful or failed run can be inspected in runs/ after an integrity check. Candidate source is text, not automatically applied to a real repository. The hash manifest establishes file integrity only; human review is needed before applying any generated code elsewhere.

## Free local coding model

Qwen2.5-Coder-1.5B-Instruct GGUF Q4_K_M, Apache-2.0:
https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF

- Official revision f86cb2c1fa58255f8052cc32aeede1b7482d4361
- SHA-256 cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046
- 1,117,320,768 bytes (1.12 GB)
- Runtime: official llama.cpp Windows Vulkan release b6327 (MIT): https://github.com/ggml-org/llama.cpp/releases/tag/b6327
- Expected directory: D:\AI-Scientist-Runtime\llama\llama-server.exe and D:\AI-Scientist-Runtime\qwen2.5-coder-1.5b-instruct-q4_k_m.gguf. Set AI_ENGINEERING_RUNTIME before launching to use a different location with the same verified file layout.
- The checkpoint is not redistributed in source. The code verifies its exact SHA-256 before inference. There is no paid API or cloud GPU. A compatible GPU/driver and existing internet/electricity resources are needed for initial download and local inference.

## Reproduce

    py -3.12 -B -m unittest discover -v
    py -3.12 agent_team.py --ticket ranges --mode team --attempts 3
    py -3.12 benchmark_team.py --ids rotate pairs ranges

The benchmark uses the same held-out cases for comparing the two workflows. Each candidate is frozen before scoring. Repeated benchmark runs are development/reproducibility comparisons, not new independent validation. The team gets more model calls and extra QA/review than a one-shot baseline; the comparison is not compute matched.

## Results and limitations

See VALIDATION.md for actual per-workflow measurements and remaining failures. This scoped application is a complete local demonstrator for software-function repair and agent orchestration, not an unrestricted autonomous software engineer, full repository coding system, or a frontier benchmark competitor.

The small local model may misunderstand requirements, emit unsupported syntax or fail to repair a bug within budget. It can also propose invalid tests, which the trusted oracle rejects. The final reviewer uses concrete independently verified counterexamples instead of trusting unsupported prose; unverified suggestions are explicitly marked advisory. The system surfaces failure rather than pretending code is correct. Do not claim universal correctness from educational tasks.


## Experimental repository repair (v2)

Use the **Repository repair** workspace to inspect a trusted Git HEAD snapshot, propose changes across existing Python files, test a disposable copy in Docker and export a Git patch. The existing function mode stays available. See [repository-mode setup and limitations](repo_mode/README.md) and [measured results](REPOSITORY_VALIDATION.md). The verified local Qwen3 4B model is the selected repository-mode default; the original 1.5B model remains selectable. No hosted inference is required.

## Reproducible release and external evaluation (Dec 28, 2026)

See [RELEASE.md](RELEASE.md) for the source-only setup and [external benchmark results](EXTERNAL_BENCHMARK_RESULTS.json). A fresh repository can recreate built-in demos with `py -3.12 -m setup_examples`; the repository dashboard creates a missing selected demo safely. On a preselected six-task subset of published QuixBugs, the iterative developer workflow fully repaired 5/6 tasks (35/37 held-out cases, 9 model calls) vs. the multi-agent team 4/6 (34/37, 31 calls). Both used identical developer round limits and mutation fallback; the team spent additional role calls. This is bounded research evidence, not a general coding claim. Therefore iterative developer is the recommended repository-mode default and the multi-agent workflow remains available for comparison. All original function-mode features remain available.
