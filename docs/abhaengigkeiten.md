# Abhängigkeiten

Wovon das Repository abhängt: Python-Pakete, Images, GitHub Actions, Dienste
und Netzquellen. Versionen sind meist festgenagelt (`uv.lock`, `==`, feste
Tags), damit jede Person und jeder CI-Lauf dasselbe bekommt. Jede Version unten
stammt aus der genannten Datei.

## Python-Pakete

Quelle: [`../pyproject.toml`](../pyproject.toml), gesperrt in
[`../uv.lock`](../uv.lock). Die Gruppe `test` schließt `train` ein:

```mermaid
flowchart LR
  LOCK[("uv.lock")]
  DEF["dependencies<br/>dvc s3, jupyterlab, matplotlib, mlflow-skinny,<br/>pre-commit, pandas, pyarrow, requests,<br/>scikit-learn"]
  DEV["Gruppe dev<br/>jupytext"]
  TRAIN["Gruppe train<br/>mlflow-skinny, pandas, pyarrow, pygit2,<br/>pyyaml, scikit-learn"]
  TEST["Gruppe test<br/>requests, pytest, pytest-cov"]
  TEST -->|"include-group"| TRAIN
  LOCK --- DEF
  LOCK --- DEV
  LOCK --- TRAIN
  LOCK --- TEST
```

Die Gruppe `train` heißt im Kommentar „zuletzt für taxi/“; im Team-Projekt
kommt sie über `test` in die Tests und in `training.yml`.

| Gruppe         | Wer installiert sie                                                               |
| -------------- | --------------------------------------------------------------------------------- |
| `dependencies` | `dvc/Dockerfile` (`uv sync --frozen --no-default-groups --no-install-project`)    |
| `dev`, `test`  | `just setup` (`uv sync --all-groups`, dazu `train`)                               |
| `test`         | `ci/test.sh` (`--only-group test`), `training.yml` (`--locked --only-group test`) |
| `train`        | `ci/train.sh`, `ci/gate.sh` (Taxi, ohne Ordner `taxi/`)                           |

## Welche Datei nutzt welche Pakete

| Datei                   | Pakete (Import)                                       | Woher                           |
| ----------------------- | ----------------------------------------------------- | ------------------------------- |
| `team/pipeline.py`      | mlflow, numpy, pandas, requests, scikit-learn, pyyaml | `uv.lock`                       |
| `team/freigabe_ci.py`   | pyyaml, dazu `pipeline`                               | `uv.lock`                       |
| `team/tests/*.py`       | pytest, pandas, numpy, pyyaml, dazu `pipeline`        | `uv.lock`                       |
| `team/team_pipeline.py` | kfp; in den Komponenten pandas, requests, sklearn     | `kfp.sh`, `packages_to_install` |
| `team/starten.py`       | kfp                                                   | `kfp.sh`                        |
| `airflow/team_dag.py`   | airflow (`airflow.sdk`), pendulum, pandas, requests   | Airflow-Umgebung                |
| `tools/md_zeilen.py`    | nur Standardbibliothek, ruft `git ls-files` auf       | –                               |

`numpy` (2.5.5) und `pyyaml` (6.0.4) kommen als Abhängigkeit anderer Pakete in
`uv.lock`; `pyyaml` steht nur in der Gruppe `train` ausdrücklich, `numpy` gar
nicht. `kfp`, `airflow` und `pendulum` stehen nicht in `pyproject.toml`: `kfp`
2.18.2 installiert `kfp.sh` in ein eigenes Image, die Komponenten installieren
`pandas==2.3.3`, `pyarrow==22.0.0`, `requests==2.34.2` und
`scikit-learn==1.7.2` beim Start. Eine Airflow-Umgebung liegt nicht im
Repository.

## Images und Werkzeuge

```mermaid
flowchart TD
  PY["python:3.14-slim"]
  PY --> DVC["dvc/Dockerfile<br/>Image shango-dvc:1"]
  PY --> TOOLS["tools/Dockerfile<br/>Image shango-tools:1"]
  PY --> KSDK["kfp.sh<br/>Image kfp-sdk:2.18.2"]
  PY --> KCOMP["Kubeflow-Komponenten<br/>team_pipeline.py"]
  UV1["uv 0.13.9<br/>ghcr.io/astral-sh/uv"] --> DVC
  PJ[("pyproject.toml<br/>uv.lock")] --> DVC
  UV2["uv 0.11.3, rust-just 1.43.0<br/>per pip"] --> TOOLS
  DVC --> SHELL["just team-shell<br/>Shell mit DVC, MLflow, Paketen"]
  TOOLS --> CHECK["just tools-check<br/>ci/check.sh all"]
  KSDK --> KY["team_pipeline.yaml<br/>und starten.py"]
```

Die beiden Images im Repository benutzen verschiedene uv-Versionen (0.13.9 und
0.11.3); `training.yml` setzt 0.13.9, `checks.yaml` die Standardversion von
`setup-uv`. `kfp.sh` ruft fest `docker` auf, nicht `$CONTAINER` wie das
justfile.

## GitHub Actions

| Action                       | Version   | Benutzt in                     |
| ---------------------------- | --------- | ------------------------------ |
| `actions/checkout`           | `v7`      | `checks.yaml`, `training.yml`  |
| `astral-sh/setup-uv`         | `v10.4.1` | `checks.yaml`, `training.yml`  |
| `actions/upload-artifact`    | `v7`      | `training.yml`                 |
| `actions/download-artifact`  | `v8`      | `training.yml`, `freigabe.yml` |
| `docker/setup-buildx-action` | `v4`      | `checks.yaml` (build)          |
| `docker/build-push-action`   | `v7`      | `checks.yaml` (build)          |
| `gh` (CLI auf dem Runner)    | Runner    | `training.yml`, `freigabe.yml` |

Dazu pre-commit (`.pre-commit-config.yaml`): `ruff-pre-commit` `v0.17.6` und
`pre-commit-hooks` `v6.0.0`. ruff 0.17.6 steht auch im justfile und in
`ci/lib.sh`.

## Dienste und Netzquellen zur Laufzeit

```mermaid
flowchart LR
  PIPE["team/pipeline.py"]
  DVC["dvc"]
  TF["infra/ Terraform, OpenTofu"]
  KFP["team_pipeline.py, starten.py"]
  PIPE -->|"Tracking, Registry"| ML["MLflow v3.18.0<br/>mlflow/compose.yaml<br/>localhost:5050"]
  DVC -->|"S3-Remote"| MINIO["MinIO, Chainguard latest<br/>minio/compose.yaml<br/>localhost:9000, 9001"]
  TF -->|"Bucket team-shango<br/>Provider aminueza/minio 3.46.4"| MINIO
  PIPE -->|"Netzlast"| SMARD["SMARD<br/>smard.de"]
  PIPE -->|"Temperatur"| BS["Bright Sky<br/>api.brightsky.dev"]
  KFP -->|"KFP_HOST, Standard localhost:8080"| KF["Kubeflow Pipelines 2.18.2<br/>kind im Devcontainer"]
```

Aus dem Container erreicht man MLflow und MinIO über `host.docker.internal`
(`just team-shell` setzt `--add-host=host.docker.internal:host-gateway`).
MinIO legt per Dienst `bucket` den Bucket `dvc` an. Kubeflow kommt im
Devcontainer (`.devcontainer/`, kind v0.33.0) über `deploy_kubeflow.sh`;
`open_ports.sh` leitet die Oberfläche auf Port 8080 weiter. `airflow/` und die
Kubeflow-Komponenten holen SMARD und Bright Sky selbst (siehe
[`python-module.md`](python-module.md)).

---

<sub>✦ Authored by Claude Opus 5.5 (claude-opus-5-5) · Anthropic · 2026-12-18</sub>
