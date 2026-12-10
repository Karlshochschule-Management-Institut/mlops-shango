# Authored by Claude Opus 5.5 (claude-opus-5-5) · Anthropic · 2026-12-10
"""Tests für den Ablauf der Freigabe-Prüfung (fahrtdauer.gate.main), ohne Internet.

Die Regel selbst (entscheiden) testet test_gate.py. Hier: Modelle laden, Prüfmonat, Ergebnisdatei,
Zusammenfassung für GitHub Actions. Kandidat und champion sind kleine Modelle auf den Beispiel-Fahrten.
"""

import json
import pickle

import pytest


class FesterFehler:
    """Ein Modell, das immer denselben Wert vorhersagt: Sein RMSE ist bekannt und groß."""

    def __init__(self, wert):
        self.wert = wert

    def predict(self, X):
        return [self.wert] * len(X)


def ablegen(ordner, modell, monat, nummer):
    ordner.mkdir(parents=True, exist_ok=True)
    with open(ordner / "modell.pkl", "wb") as f:
        pickle.dump(modell, f)
    meta = {"daten": {"monat": monat}, "lauf_nummer": nummer}
    (ordner / "modell.json").write_text(json.dumps(meta), encoding="utf-8")


@pytest.fixture
def gutes_modell(fahrten):
    from fahrtdauer.daten import bereinigen
    from fahrtdauer.merkmale import merkmale
    from fahrtdauer.training import modell_bauen

    df = bereinigen(fahrten)
    modell = modell_bauen({"n_estimators": 5, "max_depth": 6, "seed": 42})
    modell.fit(merkmale(df), df["duration"].values)
    return modell


@pytest.fixture
def pruefen(fahrten, monkeypatch, tmp_path):
    """Startet gate.main im Ordner tmp_path, laden liefert die Beispiel-Fahrten."""
    from fahrtdauer import gate

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(gate, "laden", lambda monat: (fahrten, {"monat": monat}))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)

    def starten(monat="2024-03"):
        monkeypatch.setattr("sys.argv", ["gate", "--monat", monat])
        gate.main()

    return starten


def test_laden_modell_ohne_ordner_gibt_none(tmp_path):
    from fahrtdauer.gate import laden_modell

    assert laden_modell(str(tmp_path / "gibt-es-nicht")) == (None, None)


def test_ohne_champion_wird_der_kandidat_freigegeben(pruefen, gutes_modell, tmp_path):
    ablegen(tmp_path / "kandidat", gutes_modell, "2024-01", "1")
    pruefen()
    pruefung = json.loads((tmp_path / "kandidat" / "pruefung.json").read_text(encoding="utf-8"))
    assert pruefung["ergebnis"] == "bestanden"
    assert pruefung["champion_rmse"] is None
    assert pruefung["monat"] == "2024-03"


def test_besserer_kandidat_schlaegt_den_champion(pruefen, gutes_modell, tmp_path, monkeypatch):
    ablegen(tmp_path / "kandidat", gutes_modell, "2024-02", "2")
    ablegen(tmp_path / "champion", FesterFehler(1000.0), "2024-01", "1")
    zusammenfassung = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(zusammenfassung))
    pruefen()
    pruefung = json.loads((tmp_path / "kandidat" / "pruefung.json").read_text(encoding="utf-8"))
    assert pruefung["ergebnis"] == "bestanden"
    assert pruefung["kandidat_rmse"] < pruefung["champion_rmse"]
    text = zusammenfassung.read_text(encoding="utf-8")
    assert "Freigabe-Prüfung auf 2024-03: bestanden" in text
    assert "| champion | Daten 2024-01, Lauf 1 |" in text


def test_schlechterer_kandidat_endet_mit_exitcode_1(pruefen, gutes_modell, tmp_path):
    ablegen(tmp_path / "kandidat", FesterFehler(1000.0), "2024-02", "2")
    ablegen(tmp_path / "champion", gutes_modell, "2024-01", "1")
    with pytest.raises(SystemExit) as ende:
        pruefen()
    assert ende.value.code == 1
    # Ohne bestandene Prüfung keine pruefung.json, also keine Freigabe
    assert not (tmp_path / "kandidat" / "pruefung.json").exists()


@pytest.mark.parametrize("trainingsmonat", ["2024-03", "2024-04"])
def test_pruefmonat_muss_neuer_sein_als_das_training(pruefen, gutes_modell, tmp_path, trainingsmonat):
    ablegen(tmp_path / "kandidat", gutes_modell, trainingsmonat, "1")
    with pytest.raises(SystemExit) as ende:
        pruefen("2024-03")
    assert "nicht neuer als der Trainingsmonat" in str(ende.value.code)
