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
export OPENAI_API_KEY=sk-...
export GITHUB_TOKEN=ghp_...

pr-agent --pr-url https://github.com/org/repo/pull/42 review
pr-agent --pr-url https://gitlab.com/group/project/-/merge_requests/7 describe
pr-agent --pr-url <url> ask "Is the API backwards compatible?"
```

- Set `PR_AGENT_MODEL` to change the OpenAI model (default `gpt-4o-mini`).
- Pass `--dry-run` to print the generated output without publishing it back to the provider.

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
