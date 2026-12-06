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

