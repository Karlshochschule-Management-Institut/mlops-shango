# Authored by Claude Opus 5.5 (claude-opus-5-5) · Anthropic · 2026-12-04
# Befehle für das Repo / commands for this repo. Übersicht / list: just
# Voraussetzung / requires: just, uv; für Container docker oder podman (CONTAINER=podman just …)

set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]
set dotenv-load

ruff := "${RUFF}"
container := "${CONTAINER}"
autor := "${AUTHOR}"
author_email := "${AUTHOR_EMAIL}"
mlflow_uri := "${MLFLOW_TRACKING_URI}"

# Befehle anzeigen / list recipes
default:
    @just --list

# setup the environment
bootstrap:
    git config user.name "{{autor}}"
    git config user.email "{{author_email}}"
    UV_VENV_CLEAR=1 uv venv
    uv sync
    direnv reload
    uv run pre-commit install
    uv run pre-commit run --all-files

# .venv mit Python 3.14, Projekt- und Testpakete / create .venv with project and test packages
setup:
    uv sync --all-groups

# Code formatieren, Markdown umbrechen / format code, wrap Markdown
fmt:
    uvx {{ruff}} format .
    uv run --no-project python tools/md_zeilen.py

# Linting, mit --fix wo möglich / lint, fixing what can be fixed
lint *args:
    uvx {{ruff}} check {{args}} .

# Tests mit Coverage wie in der CI / tests with coverage as in CI
test:
    bash ci/check.sh tests

# Alles prüfen wie in der CI / run all CI checks
check:
    bash ci/check.sh all

# MLflow starten, Oberfläche http://localhost:5050 / start MLflow
mlflow-up:
    {{container}} compose -f mlflow/compose.yaml up -d

# MLflow anhalten, Läufe bleiben / stop MLflow, runs are kept
mlflow-stop:
    {{container}} compose -f mlflow/compose.yaml stop

# Werkzeug-Image für taxi bauen / build the taxi tool image
dvc-build:
    {{container}} build -f taxi/Dockerfile-dvc -t dvc-shell:${DVC_VERSION} taxi

# Shell im Container, Repo unter /work, Arbeitsordner taxi / shell in the container for taxi
dvc-shell:
    {{container}} run -e MLFLOW_TRACKING_URI=${MLFLOW_TRACKING_URI} \
       -e DVC_STORAGE_ENDPOINT_URL=${DVC_STORAGE_ENDPOINT_URL} \
       -it \
       --mount "type=bind,src=${WORKSPACE_ROOT}/,target=/work" \
       -w "/work/${PWD##*/}" \
       dvc-shell:${DVC_VERSION}

# Prüf-Image bauen (tools/Dockerfile) / build the check image
tools-build:
    {{container}} build -t shango-tools:1 -f tools/Dockerfile tools

# Alle Prüfungen im Prüf-Image / run all checks in the check image
tools-check:
    {{container}} run --rm -v .:/repo -v shango-cache:/cache shango-tools:1
