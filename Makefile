.DEFAULT_GOAL := help

VENVDIR ?= ./venv
PR_AGENT ?= $(VENVDIR)/bin/pr-agent
PYTHON ?= $(VENVDIR)/bin/python
ENV_FILE ?= .env
PR_URL ?=
PR_AGENT_MODEL ?= gemini-2.5-flash
ARGS ?=

.PHONY: help review review-dry-run list-models

help: ## Display available commands
	@grep -E '^[a-zA-Z_-]+:.*?##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-18s %s\n", $$1, $$2}'

review: ## Run PR Agent review (requires PR_URL)
	@test -n "$(PR_URL)" || (echo "PR_URL is required" && exit 1)
	@set -a; [ ! -f $(ENV_FILE) ] || source $(ENV_FILE); set +a; \
	PR_AGENT_MODEL=$(PR_AGENT_MODEL) $(PR_AGENT) --pr-url $(PR_URL) review $(ARGS)

review-dry-run: ## Run PR Agent review in dry-run mode (requires PR_URL)
	@test -n "$(PR_URL)" || (echo "PR_URL is required" && exit 1)
	@set -a; [ ! -f $(ENV_FILE) ] || source $(ENV_FILE); set +a; \
	PR_AGENT_MODEL=$(PR_AGENT_MODEL) $(PR_AGENT) --pr-url $(PR_URL) review --dry-run $(ARGS)

list-models: ## List Gemini models with generateContent support
	@set -a; [ ! -f $(ENV_FILE) ] || source $(ENV_FILE); set +a; \
	$(PYTHON) -c 'import os; import google.generativeai as genai; genai.configure(api_key=os.environ["GEMINI_API_KEY"]); models = [m for m in genai.list_models() if "generateContent" in getattr(m, "supported_generation_methods", [])]; [print(model.name) for model in models]'

