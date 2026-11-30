# Shango-Power-Prediction

Our model predicts the expected electricity demand for the next day.
Users who need a simple electricity demand forecast.

## Daten

- Quelle: https://www.smard.de/
- Lizenz oder Nutzungsbedingungen: MIT
- Zeitraum: 2025-01-01 - 2025-12-31
- Umfang: Stunden
- Prüfsumme: `{'sha256': '236f5c769660a806668c547819edcd845cf57602cd62a8f7f1704342db624036'}`
## Voraussetzungen

- Docker (Docker Desktop, unter Linux auch die Docker Engine)
- Internet für den Download der Daten? Wie lange dauert ein Lauf?
- Genug Speicherplatz für die Daten, model, Docker image 

## Reproduzieren

Im Ordner mit diesem README. Jeden Befehl so hinschreiben, dass man ihn kopieren kann.

```
docker build -t shango:0.1 .
docker run --rm --mount "type=bind,src=.,target=/work" shango:0.1 python pipeline.py
```

Nur Linux: Kommt beim Schreiben in models `Permission denied`, läuft der Container als Benutzer mit der Nummer 1000 und eurer Benutzer hat eine andere (`id -u`). Dann vor dem Image-Namen `--user "$(id -u)" -e HOME=/tmp` ergänzen.

## Erwartetes Ergebnis

| Kennzahl | Wert | Erlaubte Abweichung |
| --- | --- | --- |
| modell_mape |0.0614 | <zum Beispiel ± 0,2 Prozentpunkte> |
| modell_rmse | 4344.4847| ± 0,2 Prozent |
| naiv_mape |  0.0519| ± 0,2 Prozent  |
| naiv_rmse | 4030.0086| ± 0,2 Prozent |

Warum kann die Zahl abweichen? Zum Beispiel: Die Quelle ergänzt alte Daten, anderer Prozessor.
- Wegen unterschiedlicher Bibliotheksversionen 


Wo liegen Modell und Metadaten nach dem Lauf?
- Modell : `models/model1.json`
- Metadaten: `metadata file`
- Vorhersagen: `output file` 

## Aufbau 

project/

➜  mlops-shango git:(main) ✗ tree
.
```  
├── README.md
├── 
├── docker
│   ├── shango-notebook.dockerfile
│   └── shango-notebook.yaml
├── docs
│   ├── adr
│   │   └── 0000.md
│   ├── architektur
│   │   ├── data.md
│   │   ├── monitoring.md
│   │   ├── serving.md
│   │   └── training.md
│   ├── architektur.md
│   ├── team-steckbrief.md
│   └── templates
│       └── adr-0001-vorlage.md
├── lab04
│   └── team
│       ├── Dockerfile
│       ├── models
│       │   ├── modell.json
│       │   └── modell.pkl
│       ├── notebooks
│       │   └── strombedarf_start.ipynb
│       ├── pipeline.py
│       ├── requirements.txt
│       ├── run.txt
│       └── timing-build.txt
├── main.py
|
├── src
│   └── requirements.txt
└── uv.lock
```  
   

| Datei | Aufgabe |
| ---                | ---                          |
| `pipeline.py`      | Vohersage pipeline ausführen |
| `requirements.txt` | Python Abhängigkeiten |
| `Dockerfile`       | Definiere die Docker image |
| `models/`          | gespeichertes Modell |

## Grenzen und bekannte Abweichungen

- Das Modell kann nicht in Echt-Zeit Vohersage arbeiten 




## Team

achabarek, dm-error (DME)
