# Tag 20 (Fr 18.12.): alle Aufgaben auf einen Blick

Hier steht alles, was ihr heute macht und abgebt. Die Befehle zum Kopieren, die erwarteten Ausgaben und die Tabelle „Wenn es hakt“ stehen in [README.md](README.md). Die Vorlagen für die Gruppenarbeit liegen in `team/vorlagen/`.

| Wann | Was | Abgabe bis 23:59 |
| --- | --- | --- |
| 08:00 bis 12:35 | Mitmachen 1 bis 3, gemeinsam | keine |
| 13:00 bis 14:30 | Gruppenarbeit: Wiederanlauf und Zwischenstand | eine Person pro Team |
| 14:30 bis 16:00 | Selbstlernzeit: Der März und eine Entscheidung | jede Person |

## Mitmachen (Vormittag, gemeinsam)

Eine Person teilt den Bildschirm, alle machen mit. Befehle und erwartete Ausgaben: README.md, gleichnamige Abschnitte.

1. **Vorbereitung:** `git stash`, `git pull`, Airflow von gestern im Ordner `lab18` mit `docker compose down` anhalten.
2. **Mitmachen 1, Alles starten:** das Image `taxi-train:2.0` bauen, die DAGs nach `lab18/dags` kopieren, Airflow mit MinIO, MLflow und `docker-proxy` starten. Oberflächen auf den Ports 8081, 9001 und 5050.
3. **Mitmachen 2, Neue Daten lösen das Training aus:** `taxi_monatlich` mit Monat `2024-01`, danach startet `taxi_training` von selbst. Den ersten `champion` setzt ihr in MLflow, dann folgt der Februar.
4. **Mitmachen 3, Neuer Code löst das Training aus:** in `training.py` 60 statt 30 Bäume, das Image neu bauen, `bash ../lab20/ci/ausloesen.sh 2024-02`.

## Gruppenarbeit (13:00 bis 14:30): Wiederanlauf und Zwischenstand

In eurem Breakout-Raum. Heute schreibt ihr keinen neuen Code. Ihr haltet fest, wie eure Pipeline nach einem Fehler wieder in Gang kommt, und bereitet einen kurzen Zwischenstand eures Projekts vor. Beides braucht ihr für das Abschlussprojekt.

Rollen: **A** teilt den Bildschirm und schreibt, **B** prüft gegen euren Code im Team-Repository. Wechselt nach jedem Teil, wer schreibt: Wer teilt, gibt in Teams oben über **Steuerung übergeben** die Maus an die nächste Person ab. Allein im Team: Du schreibst selbst, den Pull Request prüft die Kursleitung, trag Eli als Reviewer ein.

**1. Wiederanlaufstrategie (13:00 bis 13:50).** Kopiert `lab20/team/vorlagen/WIEDERANLAUF.md` in euer Team-Repository, Ordner `docs`. Geht eure Pipeline Schritt für Schritt durch, von den Rohdaten bis zur Freigabe (`champion`). Für jeden Schritt beantwortet ihr:

- Was kann hier schiefgehen? Mindestens ein Beispiel aus euren Daten.
- Was passiert automatisch? Wiederholungen, Meldung, Prüfung.
- Ist der Schritt idempotent? Was passiert, wenn er zweimal läuft?
- Wie startet ihr ihn neu? Der konkrete Befehl oder Klick.
- Wer erfährt davon, und wer entscheidet?

Unten in der Vorlage stehen drei Fälle, die ihr durchspielt: Die Datenquelle ist zwei Tage weg. Das neue Modell ist schlechter. Das Modell in der App macht plötzlich Unsinn. Füllt auch „Die Pipeline in einem Satz“ und „Was nie automatisch passieren darf“ aus.

**2. Zwischenstand (13:50 bis 14:30).** Kopiert `lab20/team/vorlagen/ZWISCHENSTAND.md` nach `docs`. Eine Seite, die ihr am Montag im Rückblick in 5 Minuten vorstellt:

- Euer Use Case in zwei Sätzen
- Was schon läuft, mit dem Tag, an dem es dazukam
- Ein Bild eurer Pipeline (ein Kasten pro Schritt reicht, Text ist in Ordnung)
- Was noch fehlt und was ihr als Nächstes angeht
- Ein Risiko für das Abschlussprojekt

**3. Pull Request (bis 14:30).** Beide Dateien im Team-Repository in einen Branch, zum Beispiel `docs/wiederanlauf`, Ordner `docs`, Commit, Push, Pull Request. B prüft gegen euren Code und mergt.

**Abgabe der Gruppe:** Ein Plenum gibt es nicht. Eine Person pro Team lädt bis 23:59 in Teams bei der Aufgabe von Tag 20 hoch: den Link zum Pull Request mit `docs/WIEDERANLAUF.md` und `docs/ZWISCHENSTAND.md`.

## Selbstlernzeit (14:30 bis 16:00): Der März und eine Entscheidung

Jede Person für sich, in eurem Codespace und in den Oberflächen von Airflow (Port 8081) und MLflow (Port 5050). Airflow läuft aus dem Ordner `lab18` mit beiden Compose-Dateien. Läuft es nicht mehr, dort `docker compose -f docker-compose.yaml -f ../lab20/compose.yaml up -d`.

1. In Airflow `taxi_monatlich` mit Monat `2024-03` starten.
2. Warten, bis `taxi_training` von selbst gelaufen ist. Die Run-ID beginnt mit `asset_triggered`.
3. In MLflow unter **Model registry**, `taxi-fahrtdauer`, die neue Version öffnen und ihre Tags `pruefung_…` ansehen.
4. Entscheiden: Wird die neue Version `champion`? Ändert den Alias nur, wenn ihr euch dafür entscheidet.

**Abgabe, jede Person:** bis 23:59 in Teams bei der Aufgabe von Tag 20, im Abgabebogen (Word) oder als eigene Datei:

- ein Screenshot der neuen Version mit ihren Tags `pruefung_`
- die Zeile `TRAINING 2024-03` aus `lab18/daten/meldungen.txt`, die letzte
- drei Sätze: eure Entscheidung, warum neue Daten nicht automatisch ein besseres Modell geben, und welcher Auslöser zur Taxi-App passt
- wofür ihr KI genutzt habt, falls ja

**Zur Selbstkontrolle:** Mit 60 Bäumen aus Mitmachen 3 erreicht die neue Version auf dem März einen RMSE von 5.1849 Minuten, der `champion` 5.1573. Mit 30 Bäumen sind es 5.2021.
