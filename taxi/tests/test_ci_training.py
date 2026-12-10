# Authored by Claude Opus 5.5 (claude-opus-5-5) · Anthropic · 2026-12-10
"""Tests für das Training in GitHub Actions (fahrtdauer.ci_training), ohne Internet.

laden wird durch die Beispiel-Fahrten ersetzt, params.yaml liegt in einem leeren Arbeitsordner.
"""

import json
import pickle

import pytest

PARAMS = "trainieren:\n  test_size: 0.2\n  seed: 42\n  n_estimators: 30\n  max_depth: 20\n"


@pytest.fixture
def training(fahrten, monkeypatch, tmp_path):
    """Arbeitsordner mit params.yaml, laden liefert die Beispiel-Fahrten. Gibt eine Startfunktion zurück."""
    from fahrtdauer import ci_training

    (tmp_path / "params.yaml").write_text(PARAMS, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(ci_training, "laden", lambda monat: (fahrten, {"monat": monat, "sha256": "abc123"}))
    for name in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_NUMBER"):
        monkeypatch.delenv(name, raising=False)

    def starten(*argumente):
        monkeypatch.setattr("sys.argv", ["ci_training", *argumente])
        ci_training.main()
        return tmp_path

    return starten


def test_schreibt_modell_und_metadaten(training, fahrten):
    from fahrtdauer.daten import bereinigen

    ordner = training("--monat", "2024-01", "--baeume", "5", "--tiefe", "4")
    with open(ordner / "kandidat" / "modell.pkl", "rb") as f:
        modell = pickle.load(f)
    assert hasattr(modell, "predict")
    meta = json.loads((ordner / "kandidat" / "modell.json").read_text(encoding="utf-8"))
    # gezählt werden die Fahrten nach dem Bereinigen
    assert meta["daten"] == {"monat": "2024-01", "fahrten": len(bereinigen(fahrten)), "sha256": "abc123"}
    assert meta["einstellungen"]["n_estimators"] == 5
    assert meta["einstellungen"]["max_depth"] == 4
    assert meta["rmse_minuten"] > 0


def test_ohne_github_steht_lokal_in_den_metadaten(training):
    ordner = training("--monat", "2024-01", "--baeume", "3", "--tiefe", "3")
    meta = json.loads((ordner / "kandidat" / "modell.json").read_text(encoding="utf-8"))
    assert (meta["commit"], meta["lauf"], meta["lauf_nummer"]) == ("lokal", "lokal", "lokal")


def test_in_github_actions_kommen_commit_und_lauf_aus_der_umgebung(training, monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "0123456789abcdef")
    monkeypatch.setenv("GITHUB_RUN_ID", "987")
    monkeypatch.setenv("GITHUB_RUN_NUMBER", "12")
    ordner = training("--monat", "2024-01", "--baeume", "3", "--tiefe", "3", "--ziel", "anderswo")
    meta = json.loads((ordner / "anderswo" / "modell.json").read_text(encoding="utf-8"))
    assert (meta["commit"], meta["lauf"], meta["lauf_nummer"]) == ("0123456", "987", "12")


def test_ohne_baeume_und_tiefe_gelten_die_params(training):
    ordner = training("--monat", "2024-01")
    meta = json.loads((ordner / "kandidat" / "modell.json").read_text(encoding="utf-8"))
    assert meta["einstellungen"]["n_estimators"] == 30
    assert meta["einstellungen"]["max_depth"] == 20
