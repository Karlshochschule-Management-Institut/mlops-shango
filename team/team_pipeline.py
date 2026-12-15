from kfp import dsl, compiler
from kfp.dsl import Dataset, Output

BILD = "python:3.14-slim"
PAKETE = [
    "pandas==2.3.3",
    "pyarrow==22.0.0",
    "requests==2.34.2",
]


@dsl.component(base_image=BILD, packages_to_install=PAKETE)
def daten_laden(
    von: str,
    bis: str,
    daten: Output[Dataset],
) -> int:
    """Load grid load data from SMARD and temperature data from Bright Sky.

    Save the complete DataFrame as a Dataset artifact and return
    the number of loaded rows as an integer.
    """
    import hashlib
    import time

    import pandas as pd
    import requests

    smard = "https://www.smard.de/app/chart_data/410/DE"

    staedte = {
        "Hamburg": [53.55, 9.99],
        "Berlin": [52.52, 13.40],
        "Köln": [50.94, 6.96],
        "Frankfurt": [50.11, 8.68],
        "München": [48.14, 11.58],
    }

    # Helper function: download JSON from APIs
    def json_holen(url, params=None, versuche=3):
        for versuch in range(1, versuche + 1):
            antwort = requests.get(
                url,
                params=params,
                timeout=120,
            )

            if antwort.status_code < 500:
                break

            print(f"Server error {antwort.status_code} at {url}, attempt {versuch} of {versuche}")
            time.sleep(10 * versuch)

        antwort.raise_for_status()
        return antwort.json()

    # Helper function: calculate SHA-256 checksum
    def pruefsumme(df):
        werte = pd.util.hash_pandas_object(
            df,
            index=True,
        ).values

        return hashlib.sha256(werte.tobytes()).hexdigest()

    # 1. Determine time range
    start = pd.Timestamp(von, tz="Europe/Berlin")
    ende = pd.Timestamp(bis, tz="Europe/Berlin")

    # 2. SMARD: Download grid load data
    pakete = json_holen(f"{smard}/index_hour.json")["timestamps"]

    woche_ms = 7 * 24 * 3600 * 1000

    pakete = [ts for ts in pakete if ts + woche_ms > start.value // 10**6 and ts < ende.value // 10**6]

    teile = []

    for ts in pakete:
        serie = json_holen(f"{smard}/410_DE_hour_{ts}.json")["series"]

        teile.append(
            pd.DataFrame(
                serie,
                columns=["zeit", "last_mwh"],
            )
        )

    if not teile:
        raise ValueError(f"Keine SMARD-Daten zwischen {von} und {bis}")

    last = pd.concat(teile)

    last["zeit"] = pd.to_datetime(
        last["zeit"],
        unit="ms",
        utc=True,
    )

    last = last.dropna().drop_duplicates("zeit").set_index("zeit").sort_index()

    last = last[(last.index >= start) & (last.index < ende)]

    # 3. Download temperature data in 180-day intervals
    starts = pd.date_range(von, bis, freq="180D")

    grenzen = [d.strftime("%Y-%m-%d") for d in starts if d < pd.Timestamp(bis)]

    grenzen.append(bis)

    temps = []

    for stadt, (lat, lon) in staedte.items():
        stuecke = []

        for anfang, ende_stueck in zip(
            grenzen[:-1],
            grenzen[1:],
        ):
            antwort = json_holen(
                "https://api.brightsky.dev/weather",
                params={
                    "lat": lat,
                    "lon": lon,
                    "date": anfang,
                    "last_date": ende_stueck,
                },
            )

            stuecke.append(pd.DataFrame(antwort["weather"])[["timestamp", "temperature"]])

        if not stuecke:
            raise ValueError(f"Keine Wetterdaten für {stadt}")

        t = pd.concat(stuecke)

        t["zeit"] = pd.to_datetime(
            t["timestamp"],
            utc=True,
        )

        temps.append(t.drop_duplicates("zeit").set_index("zeit")["temperature"].rename(stadt))

    temperatur = pd.concat(temps, axis=1).mean(axis=1).rename("temperatur")

    # 4. Merge grid and temperature data
    df = last.join(temperatur, how="inner")

    # 5. Create metadata
    datenstand = {
        "quelle": ("Bundesnetzagentur | SMARD.de (CC BY 4.0), DWD via Bright Sky"),
        "von": von,
        "bis": bis,
        "stunden": len(df),
        "sha256": pruefsumme(df),
    }

    # 6. Save Dataset artifact
    df.to_parquet(daten.path)

    # 7. Metadaten am Artefakt ablegen
    for name, wert in datenstand.items():
        daten.metadata[name] = wert

    print(f"Raw data: {len(df)} hours loaded")
    print(f"SHA-256: {datenstand['sha256']}")
    return len(df)

    return len(df)


compiler.Compiler().compile(team_pipeline, package_path="pipeline.yaml")
