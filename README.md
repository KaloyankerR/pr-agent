## Minimal PR-Agent

A tiny pull-request assistant that keeps only the pieces needed to run four commands against GitHub or GitLab repositories: `review`, `describe`, `improve`, and `ask`.

### Requirements

- Python 3.10+
- `OPENAI_API_KEY` for the OpenAI Chat Completions API
- Provider tokens
  - `GITHUB_TOKEN` or `GH_TOKEN`
  - `GITLAB_TOKEN`

### Installation

```bash
pip install -e .
```

### Usage

```bash
export GITHUB_TOKEN=ghp_...
export GEMINI_API_KEY=ai-...

pr-agent --pr-url https://github.com/org/repo/pull/42 review
pr-agent --pr-url https://gitlab.com/group/project/-/merge_requests/7 describe
pr-agent --pr-url https://github.com/org/repo/pull/42 improve
pr-agent --pr-url <url> ask "Is the API backwards compatible?"
```

- Supported commands: `review`, `review --dry-run`, `describe`, `improve`, `ask`.
- Set `PR_AGENT_MODEL` to change the model (default `gpt-4o-mini`; use `gemini-*` with `GEMINI_API_KEY`).
- Pass `--dry-run` to print the generated output without publishing it back to the provider.
- Copy `example.env` to `.env` to manage credentials and defaults.

### Makefile shortcuts

Once the virtual environment is ready you can drive PR Agent through `make` (the targets source `.env` automatically):

```bash
make review PR_URL=https://github.com/org/repo/pull/42
make review-dry-run PR_URL=https://github.com/org/repo/pull/42
make describe PR_URL=https://gitlab.com/group/project/-/merge_requests/7
make improve PR_URL=https://github.com/org/repo/pull/42
make ask PR_URL=<url> ARGS='"Is the API backwards compatible?"'
make list-models
```

### Architecture

1. The CLI picks a provider by inspecting the PR URL.
2. The provider downloads the PR metadata, diff, and file list.
3. A short prompt is assembled in `pr_agent/prompts.py` and sent through the thin OpenAI wrapper in `pr_agent/llm.py`.
4. The generated response is either published as a comment or used to update the PR description (for `describe`).

That's it—no manifests, plugins, or auxiliary automations.

### Development

- Run the smoke tests with `pytest` or `python -m pytest`.
- Formatters or linters are intentionally omitted to keep tooling optional.
- Contributions should stay aligned with the goal of a concise, auditable runtime.
