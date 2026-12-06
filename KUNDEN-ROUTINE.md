# Kunden-Routine – Anfrage, Angebot, Auftrag, Übergabe an Sam

> **Zweck:** Jede Anfrage und jede Bestellung läuft gleich ab und lässt sich prüfen.
> Vorlage: `vorlagen/vorlage-kunden-angebot.xlsx` (3 Blätter: Angebot, Kunden-Log, Prüfung).
> Herkunft: Aufbau eines bewährten Räumungs-Angebots von 2018. Nur die Struktur wurde übernommen,
> alle Beispieldaten sind erfunden.

## Ablauf (immer in dieser Reihenfolge)
1. **Anfrage erfassen:** Zeile im Blatt „Kunden-Log“ (ID K-001, K-002 …, Kanal, Anliegen). Status „Anfrage“.
2. **Angebot schreiben:** Blatt „Angebot“ kopieren, nur gelbe Zellen ausfüllen. Status „Angebot“.
3. **Prüfen:** Blatt „Prüfung“ muss **ALLES OK** zeigen. Sonst nicht senden.
4. **Beauftragt:** Kunde bestätigt schriftlich (Mail genügt). Status „Beauftragt“.
5. **Übergabe an Sam:** Status „Übergeben“, dazu „Übergeben an“, „Übergeben am“, „Nächster Schritt“, „Frist“.
   Spalte „Übergabe-Check“ muss **OK** sein (rot = FEHLT).
6. **Ablage:** Datei als `K-001_Nachname_Angebot.xlsx` ins Drive (Ordner „Kunden“), Kunden-Log mitpflegen.
7. **Abschluss:** Status „Erledigt“ oder „Abgesagt“.

## Übergabe-Nachricht an Sam (Vorlage, 5 Zeilen)
- Wer: ID und Vorname
- Was: Anliegen in einem Satz
- Stand: Status und Angebotsnummer
- Nächster Schritt: was Sam tut
- Frist: bis wann

## Was die Prüfung abdeckt
Positionen vollständig, gültiger MwSt-Satz, Netto-Summen stimmen, Brutto unabhängig nachgerechnet,
Kopfdaten ausgefüllt, keine doppelten IDs, Übergaben vollständig.

## Datenschutz
- Nur erfassen, was für die Anfrage nötig ist (Name, Kontaktweg, Anliegen). Keine Ausweisdaten, keine Gesundheitsdaten.
- Vorlage im öffentlichen Repo enthält **nur Beispieldaten**. Echte Kundenlogs bleiben im Drive, nie im Repo.
- Zugriff im Drive nur für André und Sam.
- Löschen nach Ablauf der gesetzlichen Aufbewahrung; Kunde kann Auskunft und Löschung verlangen.

## Gelernt aus der Altvorlage
- Die alte Summenzeile addierte alle Positionen als „7 %“ und ließ die 19 %-Zeile leer. Neu: MwSt-Satz **je Position**, Summen per `SUMIFS`.
- Die Summe deckte nur 11 von 12 Zeilen ab. Neu: eine Prüfung rechnet unabhängig nach.
- Fremde Haftungs- und Rücktrittstexte nicht übernehmen; eigene Bedingungen einsetzen und rechtlich prüfen lassen.
