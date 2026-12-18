# Wiederanlaufstrategie: <Name eurer Pipeline>

Stand: <Datum> | Team: <Kürzel>

## Die Pipeline in einem Satz

<Was läuft wann, ausgelöst wodurch? Zum Beispiel: Am Zweiten jedes Monats holt Airflow die Daten, prüft sie, trainiert und registriert das Modell als challenger.>

## Schritt für Schritt

| Schritt | Was kann schiefgehen? | Was passiert automatisch? | Idempotent? | So startet ihr neu | Wer erfährt davon, wer entscheidet? |
| --- | --- | --- | --- | --- | --- |
| Daten holen | | | | | |
| Daten prüfen | | | | | |
| Daten veröffentlichen | | | | | |
| Trainieren | | | | | |
| Registrieren und prüfen | | | | | |
| Freigeben (champion) | | | | | |

## Drei Fälle

**1. Die Datenquelle ist zwei Tage nicht erreichbar.** Was passiert am ersten Tag, was am dritten? Fehlt danach ein Monat, und wie holt ihr ihn nach?

**2. Das neue Modell ist schlechter als der champion.** Was passiert automatisch, was nicht? Wo sieht man es?

**3. Das Modell in der App liefert plötzlich unsinnige Vorhersagen.** Wie kommt ihr in wenigen Minuten auf das vorherige Modell zurück? Woher wisst ihr, welches das war?

## Was nie automatisch passieren darf

<Mindestens ein Punkt, mit Begründung.>
