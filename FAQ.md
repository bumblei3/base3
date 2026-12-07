# FAQ — base3 Chess Platform

> **base3 ist die zentrale Landing Page für zwei Schach-Varianten:**
> Schach9x9 (9×9 Brett mit Feenfiguren) und Trischach (3-Spieler Hex-Schach).
> Die Seite verwaltet keine eigene Software mehr — sie verweist auf die beiden
> eigenständigen Spiele-Repos und deren Live-Demos.

## Was ist base3?

base3 ist eine statische Landing Page (GitHub Pages, `bumblei3.github.io/base3`), die als
Eintrittspunkt für zwei eigenständige Schach-Spiele dient:

- **Schach9x9** — 9×9 Brett mit Feenfiguren (Erzbischof, Kanzler, Nachtreiter, Engel)
- **Trischach** — 3-Spieler Hex-Schach mit Stein-Schere-Papier-Kampfmechanik

base3 verwaltet **keine** eigene Spiele-Software mehr — sie ist ein Verweis-Repo,
das auf die beiden aktiven Repos zeigt.

## Wo kann ich spielen?

Beide Spiele sind als PWA (Progressive Web App) im Browser spielbar.
Die Live-Demos brauchen keine Installation.

- [Schach9x9 Live-Demo](https://bumblei3.github.io/schach9x9/)
- [Trischach Live-Demo](https://bumblei3.github.io/trischach/)

## Wo ist der Quellcode?

Der Quellcode zu den Spielen ist in den eigenständigen Repos:

- **Schach9x9:** https://github.com/bumblei3/schach9x9
- **Trischach:** https://github.com/bumblei3/trischach

base3 selbst (das Verweis-Repo) ist auf https://github.com/bumblei3/base3 —
der Code hier ist ausschließlich die Landing Page (HTML/CSS).

## Welche Versionen sind aktuell?

Die aktuellen Versionen sind:

- **Schach9x9:** v2.2.0 (2026-12-07)
- **Trischach:** v1.7.0 (2026-10-20)

Die Version-Pills, JSON-LD und README-Angaben lassen sich mit
`python3 scripts/sync-versions.py` aus den Nachbar-Repos ziehen.
Die „Was ist neu“-Bullets sind handgepflegt: Die Auto-Extraktion aus den
Release-Notes liefert dort oft Maintenance-PRs (Bundle-Aufteilung,
Abhängigkeits-Bumps), nicht das, was Besucher sehen. Deshalb schreibt das
Script die Bullets nicht.

## Was gibt es Neues?

Die Landing Page zeigt in der „Was ist neu“-Sektion die wichtigsten Änderungen
der aktuellen Versionen.

**Schach9x9 (v2.2.0):**
- Englische UI komplett: Tutor, Shop, Analyse, Replay und Kampagne zweisprachig — Deutsch bleibt gleich
- KI sucht mit den Regeln der Stellung — Rochadenrechte und En passant in Suche, Worker, Tutor und Analyse
- Tutor „Rate den Zug“ wieder wählbar — und Feedback mit einem Klick direkt aus der Partie
- Schwebende Menü-Figuren laufen wieder — das Gate hing an einer Phantom-ID und lief nie

**Trischach (v1.7.0):**
- Solo-Modus: eine Fraktion gegen die KI
- Kürzere Zugzeit, ohne die Engine zu schwächen

## Ist base3 noch aktiv?

base3 als Landing Page ist **aktiv** — sie wird gepflegt, wenn die Subprojekte
Releases haben (Version-Pills, „Was ist neu“). Die eigentliche Entwicklung
findet jedoch in den eigenständigen Repos statt (`schach9x9`, `trischach`).

base3 selbst hat keine eigene Funktionalität mehr — sie ist ein Index.

## Wie spiele ich Schach9x9?

Schach9x9 läuft im Browser — keine Installation nötig.
[Schach9x9 Live-Demo](https://bumblei3.github.io/schach9x9/)

- **Regeln:** 9×9 Brett mit den Feenfiguren (siehe unten). Zusätzlich gibt
  es einen 8×8-Modus mit klassischen Standardregeln.
- **Starten:** Klassisches Spiel, tägliches Puzzle, Kampagne Akt I–IV (Kapitel 1–25), oder Eröffnungs-Trainer.
- **KI-Gegner:** Fünf Persönlichkeiten, jede mit eigener Stärke und Spielweise.
- **Offline:** Nach dem ersten Laden lässt sich die PWA installieren und offline
  spielen.

## Was sind Feenfiguren?

Schach9x9 ergänzt das Brett um vier Feenfiguren auf einem 9×9-Brett. Erzbischof
und Kanzler stehen von Anfang an auf der Grundreihe, Nachtreiter und Engel
kommen über den Upgrade-Shop dazu:

- **Erzbischof** (7 Punkte) — Läufer + Springer. Stärker als beide Einzelfiguren,
  aber teurer in der Entwicklung.
- **Kanzler** (8 Punkte) — Turm + Springer. Vereint Turm-Kraft mit der
  Flexibilität eines Springers.
- **Nachtreiter** (6 Punkte) — ein „gleitender“ Springer: mehrere Springer-Sprünge
  in einer Linie.
- **Engel** (12 Punkte, Premium) — Dame + Springer. Die stärkste Figur des Bretts.

Die Feenfiguren verändern Eröffnung und Taktik, ohne das klassische
Schach-Grundverständnis über Bord zu werfen. Wer normales Schach kennt, findet
sofort rein; die Tiefe kommt von den neuen Figuren.

## Wie verändert sich das Spiel durch 9×9?

Ein 9×9-Brett gibt mehr Raum, mehr Figuren und mehr Bewegungsfreiheit. Das führt zu:

- **Längere Partien** mit mehr Entwicklungsmöglichkeiten.
- **Andere Eröffnungen** — bekannte 8×8-Eröffnungen lassen sich nicht 1:1 übernehmen.
- **Neue Figurenwerte** — der Engel (Dame + Springer) ist die stärkste Figur des
  Bretts; Erzbischof und Kanzler mischen Läufer bzw. Turm mit Springer.
- **KI-Persönlichkeiten** — nicht nur stärker/schwächer, sondern unterschiedliche
  Gewichtungen in der Strategie.

## Wie funktioniert Trischach?

Trischach ist 3-Spieler-Schach auf einem sechseckigen Brett. Drei Fraktionen —
Feuer 🔥, Natur 🌿, Wasser 🌊 — stehen in einem zyklischen Kampf:

- **Feuer > Natur** (Feuer verzehrt Natur)
- **Natur > Wasser** (Natur absorbiert Wasser)
- **Wasser > Feuer** (Wasser löscht Feuer)

Jede Fraktion ist stark gegen eine andere und schwach gegen die dritte.
Das Spiel ist eine permanente Neu-Berechnung von Allianzen und Risiken —
nicht nur „wer schlägt wen“, sondern „wer steht wie zueinander“.
Dazu gibt es einen Solo-Modus: eine Fraktion gegen die KI.

### Spielerisches Erlebnis

- **Drei auf dem Brett** gleichzeitig — jeder Spieler kontrolliert eine Fraktion.
- **RPS-Kampf** entscheidet Kampfausgänge zwischen gegnerischen Figuren.
- **Strategie:** Gegner über ihre RPS-Schwäche angreifen, ohne den Dritten zum
  Kingmaker zu machen.
- **KI:** Engine Alpha-Beta mit vier Persönlichkeiten und Pondering.

### Für wen ist Trischach?

- Spieler, die klassisches Schach kennen, aber nach etwas anderem suchen.
- Leute, die 3-Spieler-Mentalität ausprobieren wollen.
- Neue Spieler: Tutorial-Modus führt ein.

## Gibt es einen Blog, Roadmap oder Newsletter?

Nein — base3 ist eine statische Landing Page ohne Blog oder Newsletter.
Änderungen und Releases werden ausschließlich über die jeweiligen GitHub-Repos
(`schach9x9`, `trischach`) kommuniziert (Changelog, Releases).

## Wie kann ich beitragen?

Feedback zu base3 ist ausdrücklich erwünscht — Eindrücke, Ideen, unklare Stellen.
Bitte über das
[Feedback-Formular](https://github.com/bumblei3/base3/issues/new?template=feedback.yml).
Pull Requests bleiben für Landing-Page-Aktualisierungen (Version-Pills, neue Releases).
Eine Anleitung steht in [RELEASE.md](RELEASE.md).

Feedback zum Spiel selbst gehört in die Spiel-Repos:

- **Schach9x9:** https://github.com/bumblei3/schach9x9/issues/new?template=playtest.yml (Playtest)
- **Trischach:** https://github.com/bumblei3/trischach/issues/new?template=feedback.md (Feedback)

## Ist base3 offline-fähig?

base3 lässt sich über das Web-Manifest unter /base3/ auf den Home-Bildschirm
legen. Ein Service Worker speichert die Seite beim ersten Besuch — danach ist
sie auch offline erreichbar. Online immer frisch: network-first, der Cache ist
nur der Offline-Fallback. Die **Spiel-Demos** (Schach9x9, Trischach) sind
ebenfalls nach dem ersten Laden offline-fähig.

## Siehe auch

- [Schach9x9 Live-Demo](https://bumblei3.github.io/schach9x9/)
- [Trischach Live-Demo](https://bumblei3.github.io/trischach/)
- [GitHub — base3](https://github.com/bumblei3/base3)
- [GitHub — Schach9x9](https://github.com/bumblei3/schach9x9)
- [GitHub — Trischach](https://github.com/bumblei3/trischach)
