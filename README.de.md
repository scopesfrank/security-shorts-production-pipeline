🌐 [English](README.md) · [Deutsch](README.de.md)

# security-shorts-production-pipeline

[![docs-ci](https://github.com/scopesfrank/security-shorts-production-pipeline/actions/workflows/docs-ci.yml/badge.svg)](https://github.com/scopesfrank/security-shorts-production-pipeline/actions/workflows/docs-ci.yml)

> **Status: sanitisierte Fallstudie eines Live-Produktivsystems.** Die Pipeline läuft produktiv;
> dieses Repository ist ein **sanitisierter Snapshot** - Architektur, Gates und Methode plus
> Beispiel-Artefakte. Es ist **nicht der komplette Produktionscode**, keine Daten und keine
> Zugangsdaten - siehe [SECURITY.md](SECURITY.md).

Eine technische Fallstudie über ein **automatisiertes Kurzvideo-Produktionssystem** mit
eingebauter **Governance und zwei bewussten menschlichen Checkpoints**. Kein Content-Kanal - die
Pipeline dahinter.

Der Kanal selbst ist der Proof of Concept: [Frank Scopes auf YouTube](https://www.youtube.com/channel/UCJNamCLkcXF6uTaJfUu63yA)
(IT-Sicherheits- und Betrugsprävention, *„Sicherheit darf nie langweilig sein."*). Er läuft in
**zwei Sparten**:

- **9:16-Shorts** - die Live-Linie (2D-Comic-Look): **60+ Folgen online und öffentlich**
  (Stand: Dezember 2026; siehe den oben verlinkten Kanal), geplant sind **170**.
- **16:9-Videos** - die stilisierte **3D-CGI**-Linie (**alpha**): dieselben Themen in anderem Look
  und für eine andere Zielgruppe, ebenfalls **170** geplant.

Dieses Repository dokumentiert und zeigt das **System**, das sie erzeugt.

> **Fokus dieses Repos ist die Technik:** zwei parallele Produktionslinien (2D-Comic / 3D-CGI),
> ein Blender/RunPod-Renderweg, ein YouTube-Data-API-v3-Upload-Runner, deterministische QA-Gates und
> EU-AI-Act-Transparenz - betrieben mit zwei bewussten menschlichen Checkpoints je Folge.

## Das Problem

Kurze Sicherheitsclips mit max. 45 s Länge in stetiger Kadenz von Hand zu produzieren
skaliert nicht - und
vollautomatische Generierung ohne Prüfungen ist schlimmer als nichts: ein Videomodell rendert
bereits bereitwillig sechs Finger, ein fremdes Logo, Buchstabensalat oder eine weggedriftete
Figur. Ziel war eine Pipeline, die **schnell und automatisch ist, wo es sicher ist, deterministisch
prüft, und den Menschen entscheiden lässt**.

## Architektur - zwei Produktionslinien, ein Governance-Modell

![Zwei Produktionslinien, ein Governance-Modell](docs/diagrams/architecture.svg)

- **9:16-Linie - 2D-Comic-Look (erzählt, ohne Lippensync).** Live und fertig: **60+ Folgen online
  und öffentlich** (Stand: Dezember 2026), geplant sind **170**. Mit Bildmodell + ffmpeg gebaut, erzählt mit dem **eigenen
  Stimmklon**.
- **16:9-Linie - stilisierter 3D-CGI-Look (Lip-Sync geplant).** Noch **alpha**. Echte Blender-Szenen,
  gerendert auf RunPod, dieselben Themen in neuem Look für eine andere Zielgruppe; ebenfalls **170**
  geplant. Die Render-Videos landen in der **16:9-Sparte** des Kanals.

Beide teilen **dieselben Konzeptregeln, dieselben schreibgeschützten Referenzblätter und denselben
Uploader** - so können die Leitplanken zwischen den Linien nicht auseinanderdriften, während die
Bauwege unabhängig bleiben. Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Zwei menschliche Checkpoints je Folge - in beiden Linien:** das Skript wird **vor** dem
Produktionsstart von einem Menschen freigegeben, das fertige Video **nach** dem privaten Upload.
Details: [docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## Pipeline & Gates

![Pipeline je Folge](docs/diagrams/pipeline.svg)

Fünf Baustufen (Skript-JSON → Voiceover → Blender-Szene → RunPod-Render → Montage) mit **harten
Gates dazwischen** und einer fortsetzbaren `state.json` je Folge - stürzt ein Lauf ab, setzt er an
der fehlgeschlagenen Stufe wieder an, statt bereits fertige Arbeit erneut zu bezahlen. Retry-Limits
und ein Budget-Circuit-Breaker stecken im Zustand. Details: [docs/PIPELINE.md](docs/PIPELINE.md).

Die 3D-Linie baut die Szene als **echte Geometrie in Blender** - vier Phasen
(Normalisieren → Layout → Posing → Licht), Phasen 1–3 und alle QA-Renders lokal zu null GPU-Kosten,
nur der finale Render auf einem abgerechneten Pod. Details:
[docs/BLENDER-RUNPOD.md](docs/BLENDER-RUNPOD.md).

### Echtes Ergebnis - ein Beispiel je Linie

<table>
<tr>
<td align="center" width="50%"><img src="assets/renders/comic-panel-ep01-phishing.png" width="280" alt="2D-Comic-Panel"></td>
<td align="center" width="50%"><img src="assets/renders/blender-render.png" width="280" alt="3D-Blender-Render"></td>
</tr>
<tr>
<td align="center"><b>2D-Comic-Linie - (final)</b></td>
<td align="center"><b>3D-CGI-Linie - (alpha)</b></td>
</tr>
</table>

*Links: echte 2D-Ausgabe - Comic-Panel aus der Panel-Pipeline (1080×1920).*
*Rechts: echte 3D-Ausgabe (alpha) - 720×1280-Blender-Render vom Pod-Runner. Diese Alpha-Testrender sind noch 9:16; Zielformat der Sparte ist 16:9.*

## Wo es läuft: lokal, Pod oder gehostet

Die Pipeline ist **modular**: jede Stufe hat ein definiertes Artefakt und ihr eigenes Gate, läuft also
**lokal, auf einem Pod oder gegen eine gehostete API** hinter derselben Schnittstelle. „Läuft das
lokal?" ist damit eine **Entscheidung je Stufe**, kein Ja/Nein - und sie läuft **vollständig lokal**,
sobald die Hardware passt ([docs/LOCAL-ONLY.de.md](docs/LOCAL-ONLY.de.md) · [EN](docs/LOCAL-ONLY.md)).

![Deployment-Topologien](docs/diagrams/topologies.svg)

Vollständig lokal heißt: **vier Stufen** ziehen aufs Gerät (Skript-LLM, Bildgenerierung,
Phase-4-Render, Vision-QA); der eigene Stimmen-Klon, der Blender-Bau und die Whisper-Rückprüfung
laufen schon lokal.

## Automatisierungsgrad - begrenzte Vollmacht

![Automatisierung mit begrenzter Vollmacht](docs/diagrams/governance.svg)

- **Vollautomatisch:** Themen-Eingang, Skript, Voiceover, Szenengenerierung, Render, Montage,
  Metadaten.
- **Deterministische Prüfungen (Code):** Schema-Validierung, Shot-Anzahl / Dauer / Wortzahl,
  −14 LUFS Lautheit, Retry-Limits, Budget-Circuit-Breaker und ein Uploader, der das Ergebnis vor
  der Erfolgsmeldung nachprüft. Die Vision-QA ist ein *probabilistischer* Prüfer (gepinntes
  Modell + feste Checkliste) hinter einem *deterministischen* Gate: hartes Pass/Fail, Limits,
  Quarantäne.
- **Der Mensch entscheidet:** Skript-Freigabe **vor** der Produktion, Veröffentlichung **nach** dem
  Upload, finaler Ton, eine Aufnahme zur Neuproduktion markieren. **Nichts wird je automatisch
  veröffentlicht.** Details: [docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## Upload-Automatisierung - YouTube Data API v3, privat zuerst

![Upload-Ablauf](docs/diagrams/upload-sequence.svg)

`api_upload_one.py` (der Produktions-Runner - nicht Teil dieses Snapshots) liefert jede Folge über die **offizielle YouTube Data API v3** (OAuth 2.0,
`videos.insert`) aus: ein Upload pro Auftrag, streng sequenziell und **durch Zurücklesen der
Ergebniszeile verifiziert** - der Exit-Code ist nur dann 0, wenn Sichtbarkeit = privat *und* die
KI-Kennzeichnung gesetzt ist. Alle Sicherheits-Flags werden explizit geschrieben
(`privacyStatus=private`, `selfDeclaredMadeForKids=false`, `containsSyntheticMedia=true`). Details:
[docs/UPLOAD-AUTOMATION.md](docs/UPLOAD-AUTOMATION.md) · sanitisierter Auszug:
[`examples/api_upload_excerpt.py`](examples/api_upload_excerpt.py).

> **Zu YouTubes Nutzungsbedingungen:** der Upload nutzt den **eigenen, vorgesehenen Weg** der
> Plattform - die YouTube Data API v3 mit ausdrücklicher OAuth-Zustimmung des Kanalbetreibers -
> keine UI-Automatisierung. Die KI-Kennzeichnung (`status.containsSyntheticMedia`) wird über die API
> gesetzt, der Runner muss die Studio-Oberfläche nie steuern. Begründung in
> [docs/UPLOAD-AUTOMATION.md](docs/UPLOAD-AUTOMATION.md).

## Voice-Clone-Governance

Der Erzähler ist ein Klon der **eigenen Stimme des Kanalbetreibers**, genutzt in **beiden
Produktionslinien** (Linie A Panel-Voiceover, Linie B geplantes Lip-Sync-Voiceover) - keine fremde
Stimme wird imitiert, die Einwilligung ist inhärent. **Keine Rohstimmdaten und keine
Klon-Modellgewichte werden veröffentlicht:** ein Stimm-Embedding ist biometrisch sensibel und bleibt
vollständig außerhalb dieses Repositories. Dokumentiert wird nur die *Methode*. Details:
[docs/COMPLIANCE.md](docs/COMPLIANCE.md).

## QA & Compliance

Die Prüfungen laufen **automatisch zwischen den Stufen, in beiden Linien**. Das **Gate** ist
deterministischer Code mit hartem Pass/Fail (ein Fehlschlag würfelt neu, max. 2×, dann Abbruch oder
Quarantäne). Eine Prüfung darin ist *nicht* deterministisch - der **Stiltreue**-Prüfer ist ein
probabilistisches Vision-LLM (gepinntes Modell + feste Checkliste), daher ist sein Urteil eine
**bewertete** Prüfung hinter einer festen Schwelle, keine harte Regel; das Gate drumherum bleibt
deterministisch:

![Automatisierte QA & Compliance - die vier Prüf-Familien](docs/diagrams/qa-checks.svg)

- **Stiltreue & Verfremdung:** Vision-LLM gegen Referenzblätter - Charakter-/Stil-Drift, Farbwelt
  (Petrol + Gold); stilisierter Look, keine Ähnlichkeit mit realen Personen oder Marken.
- **Markenrechte & Text:** keine fremden Logos / Marken, keine echten Kartennummern, kein
  Buchstabensalat; nur reservierte Beispiel-Domains (`.example`, `.test`).
- **Medien-QA:** Wortzahl & Timing, Whisper-Transkript gegen Skript (Anglizismen), Lautheit
  −14 LUFS + Ducking, Safe Zones.
- **Compliance (EU AI Act Art. 50 Abs. 4/5):** synthetischer Inhalt wird gegenüber Zuschauern und
  Plattform als KI-generiert gekennzeichnet; YouTube-Flag „verändert/synthetisch" und „nicht für
  Kinder" werden je Folge gesetzt und vom Uploader verifiziert. **Kein Hochrisiko** - keine
  Art.-6-Einstufung.
- **Prozess-Leitplanken:** Schema-Validierung (`validate_paket.py`), Retry-Limits (2× Render /
  1× Final-Render), Budget-Circuit-Breaker, Themen-Gedächtnis (Anti-Wiederholung), deterministisches Logging.

## Betrieb & Impact

- **Zwei Sparten, je 170 Folgen geplant:** die **9:16-Shorts**-Linie (2D-Comic-Look - live,
  **60+ Folgen online und öffentlich**, Stand: Dezember 2026) und die **16:9-Videos**-Linie (stilisierter 3D-CGI -
  **alpha**, dieselben Themen, anderer Look, andere Zielgruppe).
- **Privat-zuerst und menschlich freigegeben.** Zwei Freigabeschritte je Folge: **Skript-Freigabe
  vor** der Produktion und **Veröffentlichungs-Freigabe nach** dem Upload. Jede Folge wird **privat**
  hochgeladen, mit KI-Kennzeichnung und „nicht für Kinder". **Ein Upload pro Auftrag, streng sequenziell**, und der Auslieferungsschritt
  meldet erst **nach Verifikation** Erfolg (Sichtbarkeit *und* KI-Kennzeichnung bestätigt).
- **Fail-safe by design:** eine fehlgeschlagene Prüfung oder ein Absturz lässt die Folge privat -
  nie halb veröffentlicht.

## Repo-Aufbau

```
README.md / README.de.md   diese Fallstudie (EN / DE)
docs/
  ARCHITECTURE.md          zwei Produktionslinien, geteilte Governance
  PIPELINE.md              5 Baustufen, Gates, fortsetzbarer Zustand
  BLENDER-RUNPOD.md        der 3D-Bau- & Renderworkflow
  UPLOAD-AUTOMATION.md     YouTube-Data-API-v3-Upload-Runner
  COMPLIANCE.md            EU AI Act, YouTube-Kennzeichnung, Voice-Clone-Governance
  GOVERNANCE.md            Automatisierung mit begrenzter Vollmacht
  LOCAL-ONLY.md            vollständig lokaler Aufbau: Modelle, Hardware, Weg (EN + .de)
  diagrams/*.svg           Architekturdiagramme
assets/renders/            echte Pipeline-Ausgabe (Renders)
examples/                  sanitisierte Auszüge (Zustandsmaschine, Uploader)
```

## Ehrliche Grenzen

Neben dem, was funktioniert, damit eine Fallstudie ihre Lücken nicht versteckt:

- Die **3D-Linie ist alpha.** Die Automatisierung je Folge ist nicht abgeschlossen (der Shot-Bauer
  steht, der Treiber auf Folgen-Ebene ist in Arbeit) und sie landet in der eigenen **16:9**-Sparte.
- **Autoplay-Disclosure im Inhalt** ist empfohlen, aber noch nicht ausgeliefert (die
  plattformseitige Kennzeichnung ist es).
- **Lippensync funktioniert noch nicht.** Der audiogetriebene Mund-Formschlüssel erzeugt weiter
  Artefakte (ein dunkler Fleck am Kinn); daher wird kein lippensynchroner Shot als fertiges Beispiel
  gezeigt. Ziel ist ein echtes Mund-Rig. Bis dahin bleiben die 3D-Shots erzählgetrieben.
- Dieses Repo ist ein **sanitisierter Snapshot** - die ursprüngliche private Commit-Historie ist
  nicht enthalten.

## Entwicklung & Herkunft

Dieses System wurde aus Sicherheitsgründen zunächst in einer isolierten lokalen Umgebung entwickelt.
Dieses öffentliche Repository startet mit einem sanitisierten Snapshot: umgebungsspezifische Daten,
Betreiber-Pfade und Session-Daten wurden vor der Veröffentlichung entfernt (der öffentliche Kanal ist
absichtlich verlinkt - er ist der Proof of Concept). Alle Secrets und Zugangsdaten sind entfernt;
siehe [SECURITY.md](SECURITY.md). Die weitere
Entwicklung findet inkrementell hier statt.

**Belege statt Behauptungen:** was zählt, ist das, was tatsächlich läuft - die oben gezeigte
Pipeline-Ausgabe ist echt, und die Grenzen sind daneben dokumentiert.

## Lizenz

MIT - siehe [LICENSE](LICENSE). © 2026 Frank Scotti
