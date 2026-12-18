# Python-Dateien und ihr Zusammenspiel

Welche `.py`-Dateien es gibt, wer wen einbindet und welche Daten dabei fließen.
Nicht eingezeichnet sind die Standardbibliothek und die Pakete, die stehen in
[`abhaengigkeiten.md`](abhaengigkeiten.md). Eine Schritt-für-Schritt-Tabelle
des Teams zu `pipeline.py` (Eingang, Ausgang, Dauer) steht in
[`team/docs/PIPELINE.md`](../team/docs/PIPELINE.md).

| Datei                           | Aufgabe                                                        |
| ------------------------------- | -------------------------------------------------------------- |
| `team/pipeline.py`              | Kern: Daten laden, vorbereiten, trainieren, suchen, freigeben  |
| `team/freigabe_ci.py`           | Kandidat und Freigabe-Prüfung für `training.yml`               |
| `team/team_pipeline.py`         | Kubeflow-Pipeline: Komponenten und Ablauf, übersetzt nach YAML |
| `team/starten.py`               | Vorlage: einen Kubeflow-Lauf per Skript starten                |
| `airflow/team_dag.py`           | Airflow-DAG `team_datenabzug`: Rohdaten laden und melden       |
| `team/tests/conftest.py`        | Fixture `pipeline` und Fakes für MLflow und Web-Schnittstellen |
| `team/tests/test_pipeline.py`   | Tests für Laden, Training, Suche, Registry, Freigabe           |
| `team/tests/test_dvc_stufen.py` | Tests für `params.yaml`, die DVC-Stufen, `dvc.lock`            |
| `team/vorlage/test_pipeline.py` | Vorlage für eigene Tests (Aufgabe A4.2)                        |
| `tools/md_zeilen.py`            | Markdown auf 80 Zeichen umbrechen, auf 120 prüfen              |
| `template.py`                   | leere Datei im Wurzelordner                                    |

## Dateien untereinander

```mermaid
flowchart LR
  subgraph TEAM["team/"]
    PIPE["pipeline.py<br/>der Kern"]
    FCI["freigabe_ci.py<br/>trainieren, pruefen"]
    PY[/"params.yaml"/]
    DY[/"dvc.yaml"/]
    subgraph TESTS["tests/"]
      CONF["conftest.py<br/>Fixture pipeline, Fakes"]
      TP["test_pipeline.py<br/>test_dvc_stufen.py"]
    end
    VOR["vorlage/test_pipeline.py"]
    KFP["team_pipeline.py"]
    KY[/"team_pipeline.yaml"/]
    ST["starten.py"]
  end
  AF["airflow/team_dag.py"]

  FCI -->|"import pipeline"| PIPE
  FCI -->|"liest Abschnitt trainieren"| PY
  PIPE -->|"einstellungen_lesen"| PY
  DY -->|"cmd: python pipeline.py ..."| PIPE
  CONF -->|"sys.path und importlib"| PIPE
  TP -->|"Fixtures"| CONF
  VOR -.->|"from pipeline import pruefsumme"| PIPE
  KFP -->|"compiler.Compiler"| KY
  ST -->|"lädt hoch und startet"| KY
```

Nur drei Dateien binden `pipeline.py` ein; die Kubeflow- und die
Airflow-Fassung sind eigenständig und kopieren das Laden der Daten (siehe
*Beobachtungen*). Die Tests ersetzen MLflow und die Web-Schnittstellen durch
Fakes (`MlflowErsatz`, `RegistryErsatz`, `api_ersatz`), sie laufen ohne Netz.

## pipeline.py: der Einstieg main()

`main()` liest `params.yaml` (Option `--config`) in `EINSTELLUNGEN` und wählt
mit den Optionen genau eine Funktion. Ohne Option läuft ein Einzellauf.

```mermaid
flowchart TD
  MAIN["main<br/>argparse"] --> EL["einstellungen_lesen<br/>params.yaml"]
  MAIN -->|"--holen"| HOLEN["holen"]
  MAIN -->|"--stufe vorbereiten"| SV["stufe_vorbereiten"]
  MAIN -->|"--stufe trainieren"| ST["stufe_trainieren"]
  MAIN -->|"--protokoll"| PROT["protokoll"]
  MAIN -->|"--freigabe"| FREI["freigabe"]
  MAIN -->|"--suche"| SUCHE["suche<br/>im MLflow-Lauf"]
  MAIN -->|"ohne Option"| LAUF["lauf<br/>im MLflow-Lauf"]
```

Die ersten drei Zweige sind die DVC-Stufen aus `dvc.yaml`, die übrigen vier
startet man von Hand; sie schreiben nach MLflow.

## pipeline.py: wer ruft wen

```mermaid
flowchart TD
  HOLEN["holen"] --> LADEN["laden<br/>schreibt daten/roh.parquet"]
  LADEN --> JH["json_holen<br/>SMARD, Bright Sky"]
  LADEN --> PS["pruefsumme"]
  SV["stufe_vorbereiten"] --> VORB["vorbereiten"]
  ST["stufe_trainieren"] --> TRAIN["trainieren"]
  ST --> BEW["bewerten"]
  PROT["protokoll"] --> MD5["dvc_md5<br/>dvc.lock"]
  PROT -.-> EXT["git, dvc per subprocess<br/>MLflow Tracking"]
  SUCHE["suche"] --> VAL["validierung"]
  SUCHE --> TRAIN
  LAUF["lauf"] --> SPEI["speichern<br/>models/modell.pkl, .json"]
  LAUF --> ALS["als_challenger"]
  ALS -.-> REG["MLflow Registry<br/>Alias challenger"]
  FREI["freigabe"] -.-> REG
```

Nicht gezeichnet, damit das Bild lesbar bleibt: `suche`, `lauf` und `freigabe`
rufen außerdem `laden`, `vorbereiten` und `bewerten`; `suche` und `lauf`
rufen `trainieren`. Gestrichelt sind Aufrufe nach außen.

## Daten durch die DVC-Pipeline

`dvc.yaml` ruft `pipeline.py` dreimal mit einer Stufe auf. Die Stufen tauschen
Dateien aus, nicht Variablen. `protokoll` ist keine DVC-Stufe: Es liest
`dvc.lock` und `metriken.json` und hält den committeten Stand in MLflow fest.

```mermaid
flowchart LR
  P1[/"params: daten_von, daten_bis, staedte"/] --> S1
  S1["holen"] --> D1[("daten/roh.parquet")]
  D1 --> S2
  P2[/"params: test_wochen"/] --> S2
  S2["vorbereiten"] --> D2[("daten/teile.pkl")]
  D2 --> S3
  P3[/"params: seed, trainieren"/] --> S3
  S3["trainieren"] --> D3[("models/dvc-modell.pkl")]
  S3 --> D4[("metriken.json")]
  D4 --> PR
  LOCK[/"dvc.lock"/] --> PR
  PR["protokoll<br/>python pipeline.py --protokoll"] --> ML["MLflow Lauf"]
```

`protokoll` bricht ab, wenn es Änderungen ohne Commit gibt oder Daten im
DVC-Remote fehlen (`dvc status --cloud`).

## freigabe_ci.py

```mermaid
flowchart TD
  subgraph TR["trainieren"]
    A1["parameter<br/>params.yaml, Abschnitt trainieren"] --> A2["pipeline.laden, vorbereiten"]
    A2 --> A4["pipeline.trainieren, bewerten"]
    A4 --> A6["pipeline.speichern nach kandidat/"]
  end
  A6 --> K[("kandidat/modell.pkl<br/>kandidat/modell.json")]

  subgraph PF["pruefen"]
    B1["pipeline.laden, vorbereiten"] --> B2["laden_modell kandidat, champion"]
    B2 --> B4["pipeline.bewerten<br/>auf demselben Testteil"]
    B4 --> B5{"besser als VERGLEICH<br/>und als champion?"}
  end
  K --> B2
  B5 -->|"ja"| OK[("kandidat/pruefung.json")]
  B5 -->|"nein"| EXIT["sys.exit 1"]
```

Die Regel steckt in vier Konstanten von `pipeline.py`: `ZIEL`,
`KLEINER_IST_BESSER`, `VERGLEICH` und `MINDESTENS_BESSER`. Gibt es keinen
champion, zählt nur der Vergleich mit der naiven Prognose. Die Regel wird an
zwei Stellen angewendet, mit zwei verschiedenen champions:

- `pipeline.freigabe()` vergleicht in der **MLflow Registry** die Aliase
  `champion` und `challenger` und schreibt das Ergebnis als Tags.
- `freigabe_ci.pruefen()` vergleicht mit dem Modell im **GitHub-Release** mit
  *Latest*.

## Kubeflow: team_pipeline.py

`team_pipeline.py` beschreibt die Pipeline `team-pipeline` mit dem KFP SDK.
Jede Komponente läuft in `python:3.14-slim` und installiert ihre Pakete
selbst. `kfp.sh` führt das Skript im Image `kfp-sdk:2.18.2` aus;
`python team_pipeline.py` schreibt `team_pipeline.yaml`.

```mermaid
flowchart TD
  IN(["Parameter: von, bis, mindestens,<br/>test_wochen, learning_rate, max_iter, seed"])
  IN --> DL["daten_laden<br/>Ausgang daten, Zeilenzahl"]
  DL --> G{"dsl.If: Zeilen >= mindestens"}
  G -->|"genug-daten"| W["weiter"]
  G -->|"genug-daten"| V["vorbereiten<br/>Ausgang teile"]
  V --> T["trainieren<br/>Ausgang modell, kennzahlen"]
  V --> VH["vorhersagen<br/>Ausgang vorhersage"]
  T --> VH
  G -->|"zu-wenig-daten, dsl.Else"| AB["abbrechen"]
```

Die Artefakte (`Dataset`, `Model`, `Metrics`) reicht Kubeflow zwischen den
Komponenten weiter, nicht das Dateisystem wie bei DVC. Die übersetzte
`team_pipeline.yaml` im Repository ist älter als das Skript (siehe
*Beobachtungen*).

## Airflow: team_dag.py

```mermaid
flowchart LR
  P(["DAG team_datenabzug<br/>schedule None, Params von, bis"])
  P --> L["Task laden<br/>SMARD, Bright Sky"]
  L --> D[("/opt/airflow/daten/team/<br/>daten.parquet")]
  L -->|"XCom: pfad, zeilen, sha256"| M["Task melden<br/>Zeile ins Log"]
```

Der DAG startet nur von Hand (`schedule=None`) und lädt dieselben Daten wie
`pipeline.laden()`, ohne `pipeline.py` einzubinden.

## Beobachtungen

**Nicht durch einen Lauf bestätigt**, nur aus dem Lesen der Dateien
(2026-12-18, Commit `02ee165`):

1. **Das Laden steht dreimal im Code**: `pipeline.laden()`,
   `team_pipeline.daten_laden` und der Task `laden` in `airflow/team_dag.py`.
   Die Städte, `SMARD` und die Stücke von 180 Tagen sind jeweils kopiert.
   Kubeflow-Komponenten müssen eigenständig sein, eine Änderung muss aber an
   drei Stellen nachgezogen werden.
2. **`team_pipeline.yaml` passt nicht zu `team_pipeline.py`.** Die YAML hat
   keine Komponente `vorhersagen` und eine ältere Beschreibung („… vorbereiten
   und trainieren“). Sie wurde offenbar vor der letzten Änderung am Skript
   übersetzt.
3. **Drei Sätze Standardwerte für das Training**: `EINSTELLUNGEN` in
   `pipeline.py` (`learning_rate=0.1`, `max_iter=100`), `params.yaml`
   (`learning_rate: 0.5`, `max_iter: 50`) und `team_pipeline()`
   (`learning_rate=0.1`, `max_iter=300`).
4. **`starten.py` ist noch die Taxi-Vorlage**: Beispiele mit
   `taxi_pipeline.yaml`, Experiment und Laufname `taxi-pipeline`.
5. **Ungetestete Dateien zählen zur Coverage**: `freigabe_ci.py` und
   `starten.py` (siehe [`workflows.md`](workflows.md#beobachtungen), Punkt 1;
   lokal bestätigt).

---

<sub>✦ Authored by Claude Opus 5.5 (claude-opus-5-5) · Anthropic · 2026-12-18</sub>
