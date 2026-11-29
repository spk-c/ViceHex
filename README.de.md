# ViceHex – GTA VI Save Editor für PS5, Xbox & VIctory

[English README](README.md) · [Projektwebsite](https://spk-c.github.io/ViceHex/) · [Downloads](https://github.com/spk-c/ViceHex/releases/latest)

![ViceHex GTA VI Spielstand-Editor](assets/banner.png)

**ViceHex ist ein kostenloser Open-Source-Editor für GTA VI (GTA 6) Story-Modus-Spielstände auf der PS5 sowie für lokale Xbox-/VIctory-Spielstände in der Entwicklungs-Vorschau.** Der PS5-Transfer nutzt die integrierte Datenübertragung und benötigt keinen Jailbreak.

![Demo des ViceHex-Webpanels mit synthetischen Beispieldaten](assets/demo.gif)

Die Demo verwendet fiktive Daten; keine Konsole ist verbunden.

## Unterstützte Spielstände

| Quelle | Unterstützung |
|---|---|
| PS5 | Story-Modus, integrierter Datentransfer ohne Jailbreak; GarlicSaves für verschlüsselte Konsolentransfers |
| Xbox / VIctory | Entwicklungs-Vorschau: lokale ASAV-v2-Spielstände untersuchen, bearbeiten und mit separat bereitgestelltem, geprüftem Codec neu verschlüsseln |
| Entschlüsselte JSAV v3 | Lokal untersuchen, bearbeiten und vergleichen, ohne Konsole oder GarlicSaves |
| Innere PS5-ASAV v1 | Experimentelle lokale Bearbeitung mit separat bereitgestelltem Codec |

Die Xbox-/VIctory-Bearbeitung wurde im lokalen Entwicklungsstand auf Dateiebene mit einem tatsächlichen VIctory-Spielstand getestet. Direkttransfer von einer Xbox-Konsole, Xbox-Cloud-Spielstände und erfolgreiches Laden im Spiel sind nicht verifiziert. Die aktuell veröffentlichten Downloads enthalten diese Entwicklungsfunktionen möglicherweise noch nicht. Originale sichern und nur Kopien bearbeiten.

## Funktionen

- Unterstützte Bank- und Bargeldbestände, Waffen und Munition bearbeiten.
- Charakterwerte, Fähigkeiten, Gesundheit, Rüstung und Spielfortschritt bearbeiten.
- Unterstützte Kartenbereiche und Story-Cheat-Einträge verändern.
- Bereits entschlüsselte JSAV-Dateien lokal untersuchen und vergleichen.

ViceHex ist eine öffentliche Beta. Eine vollständige Kompatibilität mit allen Spielversionen, GTA Online, dauerhaftem Godmode oder Never Wanted wird nicht behauptet.

## Installation

Lade unter [GitHub Releases](https://github.com/spk-c/ViceHex/releases/latest) das passende Paket herunter.

| Plattform | Paket | Start |
|---|---|---|
| Windows x64 | Setup-EXE oder ZIP | Pro Benutzer installieren oder ZIP entpacken und ViceHex.exe starten |
| Linux x64 | TAR.GZ | Entpacken, ./ViceHex --open ausführen |
| macOS ARM64 (Apple Silicon) | ZIP | Entpacken, ViceHex.app öffnen |
| macOS x64 (Intel) | ZIP | Entpacken, ViceHex.app öffnen |

Prüfe die SHA-256-Prüfsumme. Die Windows- und macOS-Pakete sind nicht produktiv signiert; beachte die Betriebssystemwarnungen.

## PS5-Spielstand per Datentransfer bearbeiten

1. PS5 und Computer im selben vertrauenswürdigen Heimnetz verbinden.
2. ViceHex öffnen und mit deinem eigenen GarlicSaves-Konto anmelden.
3. Den Anweisungen zur Kopplung und zum Download folgen.
4. Eine unveränderte Sicherung aufbewahren.
5. Unterstützte Werte bearbeiten und den Spielstand zurückübertragen.

Das lokale Webpanel läuft standardmäßig unter `http://127.0.0.1:7283/`. Für die Ver- und Entschlüsselung sowie Transferschlüssel wird der externe Dienst [GarlicSaves](https://garlicsaves.com/) benötigt. Die Offline-Analyse bereits entschlüsselter JSAV-Dateien benötigt diesen Dienst nicht.

Bei Netzwerkproblemen siehe [PS5-Transfer-Anleitung](docs/transfer-network.md).

## Entwicklung

Python 3.11 oder neuer wird empfohlen. Die Startskripte `scripts/run_from_source.bat` und `scripts/run_from_source.sh` richten die Abhängigkeiten ein.

[Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Mitwirken](CONTRIBUTING.md) · [Sicherheit](SECURITY.md)

Falls ViceHex hilfreich ist, unterstütze das Projekt mit einem GitHub-Stern oder einem reproduzierbaren Fehlerbericht. Bitte keine persönlichen Spielstände oder Zugangsdaten veröffentlichen.

## Lizenz

Based on Save Garage by NotHGM. [Vollständige Quellenangabe](CREDITS.md#vicehex).

Save Garage © 2026 NotHGM. ViceHex ist eine modifizierte, nicht offizielle Version von Save Garage und wird nicht von NotHGM entwickelt, geprüft oder unterstützt. Änderungen durch ViceHex am 29.11.2026. [Änderungshinweise](docs/MODIFICATIONS.md).

[GNU GPL v3](LICENSE). Hinweise zu Drittanbieter-Code und Bildmaterial: [NOTICE](NOTICE), [Credits](CREDITS.md). ViceHex ist ein inoffizielles Fanprojekt und steht nicht in Verbindung mit Rockstar Games oder Take-Two Interactive.

## Lokaler Dateimodus (Vorschau)

ViceHex mit `--offline` starten. Unter http://127.0.0.1:7284 lassen sich exportierte innere JSAV-Dateien und mit separat bereitgestelltem Codec ASAV-Dateien im vollständigen Editor bearbeiten. Kein GarlicSaves-Login nötig. Der äußere PS5-Container und die Rückübertragung bleiben getrennt. Die lokale Xbox-/VIctory-Unterstützung für exportierte innere ASAV-v2-Dateien befindet sich in der Entwicklungs-Vorschau. Details: [Offline-Dateien](docs/OFFLINE_FILES.md).
