# ViceHex – lokale Savegame-Analyse

Diese Werkzeuge verarbeiten ausschließlich bereits entschlüsselte JSAV-Dateien. Sie benötigen weder GarlicSaves noch Netzwerkzugriff. Kein Original wird verändert.

## Befehle

Im Projektordner mit Python 3.11:

    py -3.11 engine/local_analysis.py inspect PFAD_ZUM_JSAV
    py -3.11 engine/local_analysis.py diff ORIGINAL BEARBEITET --limit 500
    py -3.11 engine/local_analysis.py hex PFAD_ZUM_JSAV --offset 0x100 --length 256
    py -3.11 engine/local_analysis.py edit-copy ORIGINAL NEUE_DATEI edits.json
    py -3.11 tools/analyze_session.py SESSION_ORDNER AUSGABE_ORDNER

Beispiel für edits.json:

    {"world":{"health":250,"armour":"full"}}

edit-copy nutzt den vorhandenen validierenden savedit-Kern; die Zieldatei darf noch nicht existieren. Exportiert werden nur entschlüsselte JSAV-Dateien, keine PS5-Container. Ein PS5-Test und ggf. erneute Verschlüsselung sind separat notwendig.

## Interpretation

Der strukturierte Diff vergleicht Abschnitte nach Hash statt nach Offset. Arrays werden positionsweise verglichen; Einfügungen können viele Folgeänderungen erzeugen. Unbekannte Hashes sind Schlüssel ohne Namen in der lokalen Datenbank, nicht zwingend unbekannte Spielfunktionen. Ein Treffer eines geratenen Namens ist keine Funktionsbestätigung. Godmode und Never Wanted sind nicht verifiziert. Statistiken und Heat-Felder dürfen nicht mit einem permanenten Cheat verwechselt werden.

Private Spielstände und Reports gehören unter data/ (bereits gitignoriert). Nicht ins Repository einchecken.
