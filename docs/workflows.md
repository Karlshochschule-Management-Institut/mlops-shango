# Workflows von mlops-shango

Die drei GitHub-Actions-Workflows in `.github/workflows/`, je einer als
Diagramm. Die Diagramme sind [Mermaid](https://mermaid.js.org/) und werden von
GitHub direkt gezeichnet. Wie die Workflows zusammenspielen, steht in
[`zusammenspiel.md`](zusammenspiel.md).

| Workflow       | Startet durch                           | Zweck                          |
| -------------- | --------------------------------------- | ------------------------------ |
| `checks.yaml`  | jeden Push und jeden Pull Request       | Code prüfen, Images bauen      |
| `training.yml` | von Hand (*Run workflow*), jeder Branch | Kandidat trainieren und prüfen |
| `freigabe.yml` | von Hand, mit der Kennung eines Laufs   | geprüften Kandidaten freigeben |

## checks.yaml

Drei Jobs laufen parallel. Erst wenn alle grün sind, baut `build` die beiden
Images (Matrix mit `fail-fast: false`, Schichten-Cache `type=gha`, kein
Upload). Jeder Prüfschritt ruft ein Skript in `ci/` auf, lokal dasselbe über
`just`.

```mermaid
flowchart TD
  T(["push auf jeden Branch<br/>oder pull_request"])
  T --> F["format<br/>ci/format.sh, ci/markdown.sh, ci/parity.sh"]
  T --> L["lint<br/>ci/lint.sh"]
  T --> TE["tests, Matrix project: team<br/>ci/test.sh team, Coverage ab 80 %"]
  F --> BUILD
  L --> BUILD
  TE --> BUILD
  subgraph BUILD["build, needs: format, lint, tests"]
    B1["dvc<br/>dvc/Dockerfile, Kontext ."]
    B2["tools<br/>tools/Dockerfile, Kontext tools"]
  end
```

Ein roter Prüf-Job hält den Build an: Auf `upstream/main` (Commit `02ee165`)
ist `tests (team)` rot und `build` übersprungen, siehe *Beobachtungen*.

Jede Stufe lässt sich in GitHub unter *Settings, Variables* abschalten:
`KHMI_CHECKS=false` (alles) oder `KHMI_CHECK_FORMAT`, `_MARKDOWN`, `_LINT`,
`_TESTS`, `_PARITY`, `_BUILD`, `_COVERAGE`. `KHMI_COVERAGE_MIN` setzt die
Mindest-Coverage (Standard 80 %).

## training.yml

Zwei Jobs, beide im Ordner `team/` und mit den Paketen der Gruppe `test` aus
`uv.lock` (`uv sync --locked --only-group test`). `trainieren` legt den
Kandidaten als Artefakt ab, `pruefen` holt ihn, holt den champion aus dem
neuesten Release und wendet die Regel aus `team/FREIGABE.md` an. Nicht
bestanden heißt Exitcode 1: Der Job wird rot und es entsteht kein Artefakt
`pruefung`.

```mermaid
flowchart TD
  S(["Run workflow von Hand<br/>Branch frei wählbar"])
  S --> T1
  subgraph TRAIN["Job trainieren, working-directory team"]
    T1["checkout, setup-uv 0.13.9, Python 3.14<br/>uv sync --locked --only-group test"]
    T1 --> T3["python freigabe_ci.py trainieren"]
    T3 --> T4["upload-artifact kandidat<br/>team/kandidat/, 7 Tage"]
  end
  T4 --> P1
  subgraph PRUEF["Job pruefen, needs: trainieren"]
    P1["download-artifact kandidat"]
    P1 --> P2["gh release download modell.*<br/>nach champion/, falls es einen gibt"]
    P2 --> P3{"python freigabe_ci.py pruefen"}
    P3 -->|"bestanden"| P4["upload-artifact pruefung<br/>pruefung.json, 7 Tage"]
    P3 -->|"nicht bestanden, Exitcode 1"| P5["Job rot<br/>kein Artefakt pruefung"]
  end
```

Der Kandidat lebt nur sieben Tage als Artefakt: Wer ihn freigeben will, muss
`freigabe.yml` in dieser Zeit starten. Die Tabelle der Prüfung schreibt
`freigabe_ci.py` in `GITHUB_STEP_SUMMARY`, sie steht oben auf der Seite des
Laufs.

## freigabe.yml

Ein Mensch startet den Workflow, nachdem er die Tabelle der Prüfung angesehen
hat. Er trägt die lange Zahl aus der Adresse des Laufs von *Training* ein
(`lauf`). Zwei Sperren schützen das Release: Der Lauf muss von `main` kommen,
und das Artefakt `pruefung` muss existieren.

```mermaid
flowchart TD
  S(["Run workflow von Hand<br/>Eingabe: lauf"])
  S --> H{"Lauf kam von main?<br/>gh run view"}
  H -->|"nein"| X1["Job rot<br/>nur Läufe von main"]
  H -->|"ja, headSha als COMMIT merken"| D1["download-artifact kandidat<br/>aus dem Lauf lauf"]
  D1 --> D2{"download-artifact pruefung<br/>vorhanden?"}
  D2 -->|"nein, Prüfung nicht bestanden"| X2["Job rot<br/>Artefakt fehlt"]
  D2 -->|"ja"| R["gh release create modell-N<br/>modell.pkl, modell.json, pruefung.json<br/>--latest --target COMMIT"]
  R --> OUT[("Release modell-N<br/>ist der neue champion")]
```

`N` ist `lauf_nummer` aus `modell.json`, also `GITHUB_RUN_NUMBER` des
Trainings. Rechte: `contents: write` nur zum Anlegen des Releases,
`actions: read` zum Lesen der Artefakte eines anderen Laufs. `training.yml` und
`checks.yaml` bekommen nur `contents: read`. Die Schritte stehen direkt im
Workflow, `ci/release.sh` wird nicht aufgerufen.

## Beobachtungen

Entstanden beim Lesen der Dateien am 2026-12-18 (Commit `02ee165`). Wo nichts
anderes steht: **nicht durch einen Lauf bestätigt**. Behoben ist hier nichts,
die Punkte stehen auch in [`../TODO.md`](../TODO.md).

1. **Tests rot, Coverage 76 %.** `ci/test.sh team` misst mit `--cov=.` alle
   Dateien in `team/`. `freigabe_ci.py` und `starten.py` haben keine Tests
   (je 0 %), `ci/coveragerc` nimmt nur `team_pipeline.py` aus. Ergebnis:
   27 Tests grün, Coverage 76 % unter 80 %, die Stufe schlägt fehl.
   *Bestätigt durch einen lokalen Lauf* im Prüf-Image (`tools/Dockerfile`,
   Podman). Auf GitHub ist `tests (team)` für `02ee165` rot (Lauf
   50109808656); das Protokoll habe ich nicht gelesen.
2. **`taxi` steht noch in `ci/`.** `ci/lib.sh` hat `PROJEKTE=(taxi team)`,
   darum meldet `ci/test.sh` ohne Argument (`just test`, `just check`)
   „taxi/tests gibt es nicht“ und endet mit Fehler (*lokal bestätigt*).
   `ci/build.sh` kennt noch das Image `taxi` (`taxi/Dockerfile` fehlt), `all`
   baut es zuerst. `ci/train.sh`, `ci/gate.sh` und `ci/release.sh` arbeiten
   in `taxi/` (Modul `fahrtdauer`); kein Workflow ruft sie auf, aber
   `just train` und `just gate` tun es. Der Kopf von `ci/check.sh` ordnet sie
   `training.yml` und `freigabe.yml` zu.
3. **Doppelte Läufe.** `checks.yaml` startet bei `push` auf jeden Branch und
   bei `pull_request`. Ein Branch mit offenem Pull Request im selben
   Repository wird deshalb zweimal geprüft.
4. **Zwei champions.** `pipeline.freigabe()` vergleicht die Aliase `champion`
   und `challenger` in der MLflow Registry, `freigabe_ci.pruefen()` vergleicht
   mit dem Modell im GitHub-Release *Latest*. Die Regel ist dieselbe
   (Konstanten in `pipeline.py`), die Modelle nicht.
5. **Nur ein Teil von `params.yaml` gilt in der CI.** `freigabe_ci.py` liest
   nur den Abschnitt `trainieren`; `daten_von`, `daten_bis`, `staedte`,
   `test_wochen` und `seed` kommen aus den Standardwerten `EINSTELLUNGEN` in
   `pipeline.py`, weil `einstellungen_lesen()` nicht aufgerufen wird. Heute
   sind die Werte gleich, eine Änderung in `params.yaml` würde die CI aber
   nicht erreichen.
6. **Zwei uv-Versionen.** `tools/Dockerfile` installiert uv 0.11.3,
   `dvc/Dockerfile` und `training.yml` nutzen 0.13.9, `checks.yaml` die
   Standardversion von `setup-uv`.
7. **README beschreibt noch `taxi/`.** Die Tabelle *Zwei Projekte*, der
   Schnellstart (`just taxi-shell`, `just train-build`) und *Aufbau* nennen
   `taxi/`; das justfile hat diese Rezepte nicht mehr und den Ordner gibt es
   nicht. Auch `AGENTS.md` spricht von zwei Projekten und listet eins.

Weitere Punkte zu den Python-Dateien stehen in
[`python-module.md`](python-module.md#beobachtungen).

---

<sub>✦ Authored by Claude Opus 5.5 (claude-opus-5-5) · Anthropic · 2026-12-18</sub>
