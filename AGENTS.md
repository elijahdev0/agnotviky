# AGENTS Guide

## Project Overview
Agno is a high-performance Python runtime for building, running, and managing multi-agent systems. The repository ships three pillars:

- `libs/agno`: the core agent framework with abstractions for agents, teams, tools, knowledge, storage, workflows, and an AgentOS FastAPI runtime.
- `libs/agno_infra`: an infrastructure-focused CLI (`ag` / `agno`) that provisions and manages agent deployments across Docker, AWS, and local environments.
- `cookbook`: an extensive collection of runnable examples, demos, integrations, and evaluation scripts demonstrating framework features end-to-end.

Supporting assets include repo-level automation scripts, CI/CD workflows, performance benchmarks, contribution guidelines, and community resources documented in `README.md`.

## Key Technologies & Dependencies
- Python ≥3.12 is the primary target for development scripts (runtime support down to 3.7 per packaging metadata).
- Core libraries: `pydantic`/`pydantic-settings`, `httpx`, `typer`, `rich`, `python-dotenv`, `GitPython`, and numerous optional extras for models, tools, vector DBs, embedders, and infrastructure integrations (see `libs/agno/pyproject.toml`).
- Dev tooling: `uv` (Python package manager), `pytest`, `ruff`, `mypy`, `pytest-asyncio`, `pytest-cov`, `types-*` stubs, `timeout-decorator`.
- Infrastructure CLI depends on `typer`, `httpx`, `tomli`, `boto3` (optional), and Docker SDK (optional) per `libs/agno_infra/pyproject.toml`.
- Performance benchmarks rely on additional agent frameworks (`langgraph`, `langchain_openai`, etc.) installed via `scripts/perf_setup.sh`.

## Repository Structure
- `README.md`: overview, documentation links, telemetry note, performance rationale.
- `CONTRIBUTING.md`: branching, PR title conventions, environment setup, testing expectations.
- `CODE_OF_CONDUCT.md`, `CODEOWNERS`, `.github/ISSUE_TEMPLATE/*`, `.github/pull_request_template.md`: community standards and review workflow.
- `.editorconfig`: LF endings, UTF-8, 2-space default indent, 4 spaces for Python.
- `libs/agno/`: primary package with modules such as `agent`, `team`, `workflow`, `tools`, `models`, `knowledge`, `memory`, `vectordb`, `os`, `api`, `utils`. Tests live under `libs/agno/tests/{unit,integration}` with domain-focused subpackages.
- `libs/agno_infra/`: infrastructure CLI, mirroring tooling scripts (`scripts/format.sh`, `test.sh`, `validate.sh`) and tests in `libs/agno_infra/tests`.
- `cookbook/`: categorized examples (agents, knowledge, integrations, db, evaluations, etc.), with its own formatting/validation helpers and minimal `mypy.ini`.
- `scripts/`: repo-level automation (`dev_setup.sh`, `format.sh`, `validate.sh`, `test.sh`, `perf_setup.sh`, `run_model_tests.sh`, `cookbook_setup.sh`) built atop shared `_utils.sh` helpers.
- `evals/performance/`: benchmark scripts executed locally or via the performance workflow.

## Environment Setup
1. **Install `uv` first** (`pip install uv`)—all setup scripts depend on it.
2. Run `./scripts/dev_setup.sh` to create `.venv`, install core requirements, editable installs with `[tests]` extras, and supporting packages. _Warning_: the script deletes any existing `.venv` before recreating it.
3. Activate the environment via `source .venv/bin/activate`.
4. For cookbook-only workflows, use `./scripts/cookbook_setup.sh`; it creates `agnoenv`, installs base requirements, and editable `libs/agno[dev]`.
5. Manual alternative (if avoiding script side-effects):
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r libs/agno/requirements.txt
   pip install -e libs/agno[tests]
   pip install -r libs/agno_infra/requirements.txt
   pip install -e libs/agno_infra[dev]
   ```
6. For integration/model-specific tests, run `./scripts/run_model_tests.sh <provider>`—set the documented API keys (OpenAI, Anthropic, AWS credentials, etc.) beforehand.

## Dependency Management Guidance
- `requirements.txt` files are generated via `uv` (`./libs/agno/scripts/generate_requirements.sh`, `libs/agno_infra/scripts/generate_requirements.sh`). Regenerate after updating `pyproject.toml` dependencies.
- Extras groups expose granular installs (`agno[models]`, `agno[tools]`, `agno[vectordbs]`, `agno[pdf]`, etc.)—install only what the workflow needs to limit footprint.
- Infrastructure CLI defines extras for `aws` and `docker` (`pip install -e libs/agno_infra[aws]`).
- Keep `AGNO_TELEMETRY=false` in `.env` or exported when privacy is required; telemetry logs model usage by default.

## Local Development Workflow
- Author agents/teams/tools within `libs/agno/agno/...`. New components typically pair implementation with cookbook demos and targeted tests.
- Run examples from the cookbook (`python cookbook/<section>/<example>.py`) within an activated environment.
- Use `scripts/perf_setup.sh` followed by `source .venvs/perfenv/bin/activate` when benchmarking against other frameworks.

## Testing & Quality Checks
- Run end-to-end quality gates via `./scripts/format.sh`, `./scripts/validate.sh`, and `./scripts/test.sh` before pushing.
  - Formatting cascades into each package: `ruff format` and `ruff check --select I --fix` for import sorting.
  - Validation executes `ruff check` and `mypy` against `libs/agno` and `libs/agno_infra` (cookbook validation currently commented out at root but available as `cookbook/scripts/validate.sh`).
  - Tests invoke `libs/agno_infra/scripts/test.sh` (`pytest libs/agno_infra/tests`) and `libs/agno/scripts/test.sh` (`pytest libs/agno/tests/unit` with coverage combining reports).
- Run targeted suites directly, e.g. `pytest libs/agno/tests/unit/tools/test_toolkit.py -k Scenario`.
- Integration/model tests live under `libs/agno/tests/integration/` and require credentials indicated in `scripts/run_model_tests.sh`.
- Pytest is configured for async fixtures via `asyncio_mode = auto` in each `pyproject.toml`.

## Coding Standards
- Ruff enforces style with max line length 120, targeting Python 3.9 syntax. Import order fixes with `--select I` are part of the default workflow.
- Mypy runs with `check_untyped_defs`, `no_implicit_optional`, `pydantic.mypy` plugin, and broad `ignore_missing_imports` overrides for third-party services (`libs/agno/pyproject.toml`). Tests are excluded from strict type checking.
- `.editorconfig` ensures LF line endings and indentation conventions (2 spaces globally; Python files use 4 spaces).
- Prefer descriptive docstrings and maintainers expect cookbook examples for new features (per `CONTRIBUTING.md`).

## Git & PR Workflow
- Follow fork-and-PR process from `CONTRIBUTING.md`, branching per feature/fix.
- PR titles must match enforced regex (`[feat] Title`, `feat: title`, or `feat-some-title`); violations fail the `pr-lint` workflow.
- Reference issues with `fixes|closes|resolves #<id>` when applicable.
- Complete the PR template checklist—confirm formatting/validation scripts ran, documentation updated, tests executed, and cookbook coverage added if relevant.
- `CODEOWNERS` assigns the `@agno-agi/agno-admins` team as default reviewers.

## CI/CD Pipeline
- `.github/workflows/test.yml`: primary validation on PRs and `main` pushes—runs style checks in `libs/agno`, `cookbook`, `libs/agno_infra` and executes unit tests with coverage on Python 3.12 in a `uv`-managed venv.
- `.github/workflows/test_on_release.yml`: extended checks for release branches / manual dispatch; includes model-provider integration tests (`./scripts/run_model_tests.sh`) gated by required secrets.
- `.github/workflows/pr-lint.yml`: enforces PR title/body formatting.
- `.github/workflows/performance.yml`: manual workflow that compares Agno vs LangGraph startup performance and publishes artifacts.
- `.github/workflows/release.yml`: publishes both packages to TestPyPI and PyPI when a GitHub release is published (copies root `README.md` into `libs/agno` before building).
- `.github/workflows/stale-issues.yml`: auto-manages stale issues/prs.

## Scripts & Automation Highlights
- `scripts/dev_setup.sh`: full dev bootstrap (uses `uv`; destructive to existing `.venv`).
- `scripts/format.sh` / `scripts/validate.sh` / `scripts/test.sh`: orchestrate formatting, lint/type checks, and test coverage across packages.
- `scripts/run_model_tests.sh`: spins up a fresh venv, installs minimal deps plus requested extras, and runs integration tests for a specified model provider—review required API keys inside before execution.
- `scripts/perf_setup.sh`: prepares `.venvs/perfenv` for benchmark comparisons.
- Cookbook helper scripts (`cookbook/scripts/run_*.sh`) start local services (Postgres, Redis, clickhouse, etc.) needed by certain examples.

## Special Considerations
- Many integrations require API keys or service credentials—review `scripts/run_model_tests.sh` and relevant cookbook examples for environment variable expectations before running tests or demos.
- Telemetry is enabled by default; set `AGNO_TELEMETRY=false` for privacy-sensitive runs (notably in CI or customer environments).
- Optional extras can explode dependency footprint; install narrowly to keep CI fast and avoid unnecessary credential requirements.
- On Windows, `.bat` counterparts exist for most scripts under `scripts/` and package-specific `scripts/` directories.
- Cookbook validation is currently disabled at the root level—run `cookbook/scripts/validate.sh` manually if your changes touch examples.

## Reference & Support
- Official docs & quickstart: https://docs.agno.com (LLM-friendly index at `https://docs.agno.com/llms-full.txt`).
- Community: Discord (`https://discord.gg/4MtYHHrgA8`) and Discourse forum (`https://community.agno.com/`).
- Performance eval guidance: see `README.md` and `evals/performance/*.py`.
- Licensing: Apache-2.0 (root `LICENSE`).
- Code of Conduct: `CODE_OF_CONDUCT.md`; report issues to `help@agno.com`.

Keep this guide handy when extending Agno—adhere to the documented workflows, keep credentials out of source control, and replicate cookbook coverage whenever new functionality ships.
