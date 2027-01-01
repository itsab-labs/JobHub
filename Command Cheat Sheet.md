# Python

## Abhängigkeiten festschreiben in Datei:
python -m pip freeze > requirements.txt

## Abhängigkeiten installieren:
python -m pip install -r requirements.txt

## Windows Powershell - Packages updaten
python -m pip freeze | %{$_.split('==')[0]} | %{pip install --upgrade $_}

## Ubuntu Bash - Packages updaten
pip list --outdated --format=freeze | cut -d = -f 1 | xargs -n1 pip install --upgrade

# Markdown:
- https://www.markdownguide.org/cheat-sheet/
- https://github.com/adam-p/markdown-here/wiki/markdown-cheatsheet
- https://www.markdowntools.com/blog/markdown-syntax-cheatsheet-quick-reference-complete-guide
- https://www.markdowntools.io/cheat-sheet (most useful so far)

# Pytest

https://medium.com/@pavanboro/pytest-cheat-sheet-377964bbfab1

`python -m pytest`

# python allgemein

## Ruff – Codequalität und typische Programmierfehler

`pip install ruff`

Im projektverzeichnis:

`ruff check .`

Automatisch behebbare Fehler beheben:

`ruff check . --fix` 

Den gesamten Code einheitlich formatieren:

`ruff format .`

## Mypy – Überprüfung von Datentypen

Python ist dynamisch typisiert. Dadurch können bestimmte Fehler erst während der Programmausführung auffallen.

Mypy versucht, solche Fehler bereits vorher zu erkennen. Besonders hilfreich sind dabei Type Hints.

Einschränkung: Mypy entfaltet seinen größten Nutzen bei sauber typisiertem Code. Type Hints werden von Python selbst normalerweise nicht zur Laufzeit erzwungen, und untypisierte Funktionen werden von Mypy standardmäßig nur eingeschränkt geprüft.

Offizielle Dokumentation: https://mypy.readthedocs.io/en/stable/

`pip install mypy`

`mypy .`

## Bandit – Sicherheitsüberprüfung

https://bandit.readthedocs.io/en/latest/

Bandit analysiert Python-Code auf typische sicherheitsrelevante Fehler. 

Dazu gehören beispielsweise:
- Potenzielle SQL-Injection-Schwachstellen
- Fest im Code hinterlegte Passwörter
- Unsichere kryptografische Verfahren
- Riskante Verwendung von eval()
- Deaktivierte SSL-Zertifikatsprüfung
- Unsichere Ausführung von Shell-Befehlen

`pip install bandit`

`bandit -r . -x ./.venv` 

## pip-audit – Sicherheitslücken in Bibliotheken

Angenommen, dein eigener Code ist vollkommen korrekt. Du verwendest allerdings eine Version von Flask oder Requests, für die eine Sicherheitslücke bekannt geworden ist.

Hier hilft dir pip-audit. Es überprüft deine Abhängigkeiten anhand von Schwachstellendatenbanken.

`pip install pip-audit`

Installierte Pakete überprüfen:

`pip-audit`

Abhängigkeiten requirements.txt überprüfen:

`pip-audit -r requirements.txt`