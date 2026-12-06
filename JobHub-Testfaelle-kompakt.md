*Liste mit ChatGPT generiert am 06.12.2026*

# JobHub – Testfälle

Kompakte Checkliste für den aktuellen CLI-/Adzuna-Stand. **[Soll]** kennzeichnet noch nicht vollständig implementiertes Verhalten. TOML ist eine geplante Erweiterung. Die Checkliste beschreibt erwartetes Verhalten; die Tests wurden noch nicht ausgeführt.

## API-Abfrage Adzuna

- [ ] Gültige Zugangsdaten und Suchparameter führen zu einem erfolgreichen API-Abruf (HTTP 200); optionale Filter werden korrekt übergeben.
- [ ] Fehlende Zugangsdaten führen zu einer verständlichen Fehlermeldung, ohne einen API-Aufruf auszulösen.
- [ ] Timeout und Netzwerk-/Verbindungsfehler werden kontrolliert behandelt.
- [ ] HTTP 400, 404, 410 und sonstige HTTP-Fehler (z. B. 401/403) werden mit der vorgesehenen Fehlermeldung und dem Fehlercode ausgegeben.
- [ ] HTTP 429 (Request-Limit erreicht) wird erkannt; weitere API-Abfragen im selben Lauf werden gestoppt.
- [ ] HTTP 5xx führt zu einer Serverfehlermeldung; der ursprüngliche HTTP-Code bleibt erhalten.
- [ ] Ungültiges JSON oder eine ungültige Antwortstruktur (z. B. fehlende `results`-Liste) wird kontrolliert abgelehnt.
- [ ] Eine gültige, leere Trefferliste wird als Suche ohne Ergebnisse behandelt, nicht als Fehler.

## Paginierung und Quick-Modus

- [ ] Weitere Ergebnisseiten werden bei Bedarf abgerufen; bei vollständiger oder leerer Trefferliste endet die Suche.
- [ ] Reguläre Suchen fordern 50 Ergebnisse pro Seite und höchstens 5 Seiten pro Suchkombination an; bei möglichen weiteren Treffern erscheint ein Hinweis auf das Seitenlimit.
- [ ] Quick-Modus fordert pro Suchkombination ausschließlich Seite 1 mit bis zu 5 Ergebnissen an und verarbeitet höchstens 5 Rohdatensätze.

## Normalisierung von Stellenanzeigen

- [ ] Gültige Anzeigen werden korrekt in das einheitliche JobHub-Datenformat übertragen.
- [ ] Fehlende optionale Felder werden als `None` übernommen; gültige Zahlen und Gehaltskennzeichen (0/1) werden korrekt verarbeitet.
- [ ] Ungültige Anzeigen (z. B. fehlende ID, fehlender Titel/Link oder falscher Datentyp) werden einzeln abgelehnt; gültige Anzeigen derselben Seite bleiben erhalten.

## JSON-Suchprofile und Fehlerbehandlung

- [ ] Ein einzelnes Suchprofil sowie eine Liste mehrerer Suchprofile werden korrekt eingelesen.
- [ ] Fehlende, nicht lesbare oder syntaktisch ungültige JSON-Dateien führen zu verständlichen Fehlermeldungen.
- [ ] Ungültige Profile (z. B. fehlende oder leere `jobs`, unbekannte Felder, falsche Datentypen) werden abgelehnt.
- [ ] Ungültige Filter werden abgelehnt (z. B. nicht unterstütztes Land, negative Entfernung/Gehalt, Entfernung ohne Ort, Anzeigenalter außerhalb 1–30 Tagen).
- [ ] Fehlende Werte werden sinnvoll ergänzt (`country = at`, `max_days_old = 14`); explizite gültige Profilwerte überschreiben die Standardwerte. `null`, `false` und `0` werden gemäß der jeweiligen Feldregel behandelt.
- [ ] Bei einem ungültigen Profil innerhalb einer Profilliste wird dessen Nummer ausgegeben und keine Suche gestartet.

## CLI und Fehlerbehandlung

- [ ] Eine gültige CLI-Suche funktioniert mit Standardwerten und individuell gesetzten Filtern; Anzeigenalter ohne Angabe: 14 Tage.
- [ ] Hilfe (`--help`) und Versionsausgabe (`--version`) funktionieren ohne API-Abfrage.
- [ ] Fehlende, unbekannte oder unzulässige Argumentkombinationen (z. B. `--jobs` zusammen mit `--lcf`) werden abgelehnt.
- [ ] Ungültige Filter werden abgelehnt (Land, Anzeigenalter außerhalb 1–30 Tagen, negative Entfernung, Entfernung ohne Ort; **[Soll]** auch negatives Mindestgehalt und leere Suchbegriffe).
- [ ] Die JSON-Vorlagenerstellung funktioniert; vorhandene Dateien werden nicht überschrieben und es wird keine Suche gestartet. **[Soll]** Schreibfehler werden verständlich ausgegeben.

## Übersetzungen

- [ ] Deutsche und englische Meldungen werden entsprechend der eingestellten Sprache ausgegeben; Platzhalter werden korrekt ersetzt.
- [ ] Bei nicht unterstützter Sprache oder fehlender/leerer Übersetzung wird Englisch verwendet; fehlt auch der englische Schlüssel, erscheint `[key]`.
- [ ] **[Soll]** Fehlende oder beschädigte Übersetzungsdateien führen zu einem kontrollierten Fehler bzw. einem definierten Fallback.

## Allgemeines Programmverhalten und Fehlerbehandlung

- [ ] Mehrere Suchbegriffe und Orte eines Profils werden zu den richtigen Suchkombinationen zusammengeführt (z. B. 2 Begriffe × 2 Orte = 4 Suchen).
- [ ] Doppelte Anzeigen innerhalb eines Laufs werden anhand von Anbieter, Land und externer ID zusammengeführt; ihre Suchtreffer bleiben nachvollziehbar. Unterschiedliche Länder/IDs bleiben getrennt.
- [ ] Bei einem API-Fehler auf einer späteren Seite bleiben bereits erhaltene Anzeigen und abgelehnte Datensätze erhalten; der Lauf endet mit einer Fehlermeldung.
- [ ] Abgelehnte Anzeigen werden mit Rohdaten, Fehlergrund und Suchkontext in einer JSON-Datei gespeichert; ohne abgelehnte Anzeigen wird keine Fehlerdatei erzeugt.
- [ ] Fehler beim Schreiben der Datei für abgelehnte Anzeigen werden kontrolliert behandelt; vorhandene Dateien werden nicht überschrieben.
- [ ] Die Ergebniszusammenfassung zeigt korrekte Zahlen für eindeutige und abgelehnte Anzeigen sowie den Zeitpunkt des letzten API-Aufrufs; Fehlercodes bleiben nachvollziehbar.
- [ ] **[Soll]** Zugangsdaten werden in Ausgaben, Fehlermeldungen und Fehlerdateien nicht offengelegt.
- [ ] **[Soll]** Die bereits akzeptierten Sortierparameter `sort_by` und `sort_dir` werden nach Implementierung korrekt an die API übergeben.

## TOML (geplant)

- [ ] Eine gültige TOML-Datei wird geladen; Standardsuchwerte (14 Tage, 50 Ergebnisse pro Seite, 5 Seiten pro Suche) und Anwendungssprache werden korrekt übernommen.
- [ ] Fehlende oder syntaktisch fehlerhafte TOML-Dateien werden verständlich behandelt; ungültige Datentypen, Länder, Sprachen und Grenzwerte werden erkannt.
- [ ] CLI und JSON-Suchprofile greifen auf dieselben Standardwerte zu; explizite gültige Suchparameter überschreiben diese.
- [ ] Quick-Modus (5 Ergebnisse, 1 Seite), englische Fallback-Sprache und interne Konstanten bleiben unabhängig von der TOML-Konfiguration.
- [ ] Die spätere Flask-Oberfläche verwendet dieselbe zentrale Spracheinstellung wie die CLI (erst mit Flask prüfen).

---

Hinweis: HTTP-Fehler und Grenzfälle möglichst mit simulierten API-Antworten testen, um das Adzuna-Request-Limit zu schonen. Ein kleiner echter API-Abruf im Quick-Modus dient ergänzend als manueller Smoke-Test. Grundlage: Python-Dateien vom 01.12.2026 und die mitgeteilten Änderungen vom 06.12.2026; die aktuelle englische Übersetzungsdatei wurde nicht eingesehen. SQLite- und weitere Flask-Testfälle werden erst bei deren Implementierung ergänzt.
