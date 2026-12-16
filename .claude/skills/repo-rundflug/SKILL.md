---
name: repo-rundflug
description: Prüft viele Repos auf offene Passwörter, Platzhalter in Rechtstexten, tote Links und Google-Angaben, vergleicht mit dem letzten Lauf. Nutzen bei „Rundflug“, „alle Repos prüfen“, „Repo-Check“ oder „was ist noch offen“.
---

# Repo-Rundflug

Liest die Repos direkt. Kein Umweg über Notebooks, kein fremdes Programm, keine Änderung an Dateien.
`SKILL_ORDNER` ist der Ordner, in dem diese Datei liegt.

## Ablauf
1. Fragen, in welchem Ordner die Repos liegen. Pfad nicht raten.
2. Programm starten:
   `python3 SKILL_ORDNER/scripts/rundflug.py REPO1 REPO2 --konto GITHUB_NAME --ziel BERICHTSORDNER`
   Unter Windows heißt der Befehl meist `py` statt `python3`.
3. `rundflug.md` lesen. Jeden Befund „kritisch“ und „hoch“ selbst an der Stelle nachsehen, dann erst melden.
4. André höchstens 5 Punkte zeigen, die schlimmsten zuerst, je mit nächstem Schritt.
5. Reparaturen nur auf eigenem Zweig mit Entwurf-PR. Übernehmen erst, wenn André „merge“ sagt.

Beim nächsten Lauf mit demselben Zielordner steht oben, was neu und was erledigt ist.

## Stufen
- **kritisch:** Passwort, Schlüssel oder vertrauliche Datei in einem öffentlichen Repo
- **hoch:** Rechtstext mit Platzhaltern in einem öffentlichen Repo
- **mittel:** tote Links, kein Impressum-Link, Geheimnis in einem privaten Repo
- **niedrig:** leere Links, fehlende Google-Angaben, Sicherungskopien
- **info:** Archiv, private Vorlagen, Google-Schlüssel

## Feste Regeln
- **Der Bericht bleibt privat.** Er nennt Schwachstellen. Nie in ein öffentliches Repo und nie in einen anderen KI-Dienst kopieren. Das Programm schreibt nicht in Git-Ordner.
- Gefundene Passwörter und Schlüssel nie ausgeben, auch nicht als Zitat. Nur Datei und Zeile.
- Repos mit `nicht_anfassen` nur lesen.
- Rechtsfragen nur als „klären lassen“ melden.
- „Nicht geprüft“ immer mit nennen.
