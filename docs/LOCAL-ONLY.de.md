🌐 [English](LOCAL-ONLY.md) · [Deutsch](LOCAL-ONLY.de.md)

# Die Pipeline 100 % lokal betreiben - Analyse & Weg

Der aktuelle Aufbau ist **hybrid**. Blender-Szenenbau (Phasen 1-3), der eigene Stimmen-Klon (TTS)
und die Whisper-Rückprüfung laufen bereits **lokal**; nur der abgerechnete Render (Phase 4), die
Bildgenerierung und die Vision-QA laufen extern. Dieses Dokument zeigt, wie ein **vollständig
lokaler** Aufbau aussieht - je Stufe, mit konkreten Modellwahlen, Hardware-Stufen, Mindestanforderung,
Durchsatz-/Kostenbild und einem stufenweisen Umstiegsweg.

> **Beleg-Hinweis.** Die VRAM-/Geschwindigkeitswerte unten sind **Hersteller-, Modellkarten- bzw.
> Community-Messwerte** (verlinkt unter [Quellen](#quellen)), **keine** Messungen auf dieser
> Maschine - sie sind Planungsgrößen. Unser einziger gemessener lokaler Wert ist die ~4-GB-Render-GPU,
> weshalb Phase 4 auf RunPod läuft.

![100 % lokal - was hier schon läuft, was aufs Gerät zieht](diagrams/local-only.svg)

## Evolution - von „local-first" zu modularer Platzierung

Das Projekt startete **nicht** als Hybrid. Ursprüngliches Ziel war eine **vollständig lokale**
Pipeline - alles auf dem Gerät, für Datensouveränität und null Abrufkosten. Der Blocker war die
**Hardware**: die lokale Render-GPU (~4 GB) fährt die rechenintensiven Stufen (Phase-4-Render, große
Video-/Vision-Modelle) nicht in brauchbarer Geschwindigkeit.

Die Antwort war nicht, das lokale Ziel aufzugeben, sondern die Pipeline **modular** zu machen: jede
Stufe ist ein abgeschlossener Schritt mit definiertem Ein-/Ausgabe-Artefakt und eigenem Gate, der
**lokal, auf einem Pod oder gegen eine gehostete API** hinter derselben Schnittstelle laufen kann.
Rechenintensive Stufen wurden dann **ausgelagert** (Phase-4-Render → RunPod; Bildgenerierung und
Vision-QA → extern), während die günstigen und datensensiblen Stufen auf dem Gerät blieben
(Blender-Szenenbau, eigener Stimmen-Klon, Whisper).

Ergebnis: „lokal" ist **kein Entweder-oder** - es ist eine **Platzierungsentscheidung je Stufe**,
und die Grenze lässt sich verschieben, ohne die Pipeline umzubauen.

## Wege zum Ziel - Deployment-Topologien

Weil die Stufen modular sind, läuft dieselbe Pipeline in mehreren Platzierungen:

![Deployment-Topologien](diagrams/topologies.svg)

| Variante | Skript-LLM | TTS (Stimme) | Bild / Video | Vision-QA | Render (Ph4) | Montage |
|---|---|---|---|---|---|---|
| **A. Alles lokal** (braucht 24 GB+) | lokal | lokal | lokal | lokal | lokal | lokal |
| **B. Stimme auf Pod** | lokal | Pod | lokal | lokal | lokal | lokal |
| **C. Render auf Pod** (heute) | extern | lokal | extern | extern | Pod | lokal |
| **D. Montage auf Pod** | lokal | lokal | lokal | lokal | lokal | Pod |
| **E. Dünner Client** | extern | Pod | extern | extern | Pod | Pod |

- **A - Alles lokal:** 100 % auf dem Gerät bis zum Upload-Klick. Braucht die empfohlene/optimale Hardware (siehe Abschnitt 3).
- **B - Stimme auf Pod:** minimale Auslagerung - nur der eigene Stimmen-Klon läuft auf einem Pod (CPU ginge, nur langsam).
- **C - Render auf Pod (aktuell):** Szenenbau + TTS + Whisper lokal, Generierung + QA extern, Phase-4-Render auf RunPod.
- **D - Montage auf Pod:** alles lokal außer der ffmpeg-Montage/Encodierung auf einem Pod.
- **E - Dünner Client:** der Laptop ist nur Orchestrator; nur der Uploader bleibt lokal.

**Die 3D-Linie ist da nicht anders.** Mit passender Hardware läuft sie **100 % lokal bis zum
Upload** - der Uploader (`api_upload_one.py`) liegt auf dem Gerät und ruft die **YouTube Data API v3
über HTTPS** auf (einziger Cloud-Kontaktpunkt); die Kette braucht sonst keinen Cloud-Dienst mehr,
sobald die Render-GPU groß genug ist.

Einzige feste Ausnahme: der **Uploader** liegt immer auf dem Gerät (sein einziger externer Aufruf ist
die Plattform-API).

## 1. Was heute wo läuft (Basis)

| Stufe | Heute | 100 % lokale Option |
|---|---|---|
| Skript + Zweitmeinung (Fakten/Sprache) | LLM (extern) | lokales LLM (Qwen3 / gpt-oss) |
| Panels / Keyframes (2D-Linie) | Bildmodell (extern) | FLUX.1 in ComfyUI |
| Voiceover (eigener Klon) | **lokal** (Qwen3-TTS) | gleich, auf GPU schneller |
| 3D-Szenenbau (Phasen 1-3) | **lokal** (Blender 4.5) | unverändert |
| Finaler Render (Phase 4) | RunPod (abgerechnet) | lokale GPU (Eevee / Cycles) |
| Vision-QA (Stil, Marken, Safe Zones) | Vision-LLM (extern) | Qwen2.5-VL (Ollama) |
| Whisper-Rückprüfung + Timestamps | **lokal** (faster-whisper) | unverändert |
| Lip-Sync (optional) | RunPod (LatentSync, verworfen) | LatentSync 1.5/1.6 lokal |

„100 % lokal" betrifft also **vier Stufen** - LLM, Bild-/Videogenerierung, Phase-4-Render und
Vision-QA. Der Rest ist schon auf dem Gerät.

## 2. Lokale Modellwahl je Stufe

| Rolle | Empfohlenes lokales Modell | Lizenz | VRAM (Planung) | Hinweis |
|---|---|---|---|---|
| Skript + QA-LLM | **Qwen3-30B-A3B** (MoE, 3,3 B aktiv) Q4_K_M | Apache-2.0 | ~19-21 GB | passt auf eine 24-GB-Karte; ~177 tok/s (4090). Kleiner: Qwen3-14B, gpt-oss-20b |
| Eigener Stimmen-Klon | **Qwen3-TTS 1.7B** | Apache-2.0 | ~4 GB | bereits im Einsatz; 3-s-Voice-Clone; 0,6-B-Variante ~2-4 GB |
| Bild (Panels / Keyframes) | **FLUX.1-dev** (12 B) | FLUX.1 nicht-kommerziell* | FP16 ~24 GB / FP8 ~12 GB / Q4 GGUF ~7 GB | *FLUX.1-**schnell** ist Apache-2.0 (kommerziell) |
| Vision-QA | **Qwen2.5-VL 7B** | Apache-2.0 | Q4 ~6 GB / Q8 ~9 GB / FP16 ~17 GB | 32B Q4 ~21 GB bei mehr Qualitätsbedarf |
| Speech-to-Text | **faster-whisper large-v3** | MIT | int8 ~3 GB / fp16 ~4-5 GB | turbo ~2-3 GB; bereits lokal |
| 3D-Video (optional B-Roll) | **Wan 2.2 TI2V-5B** | Apache-2.0 | Q8 5,4 GB / Q4 3,4 GB (mit Offload) | ~9 min pro 5 s @720p (4090) |
| Lip-Sync | **LatentSync 1.5 / 1.6** | Apache-2.0 Code / OpenRAIL++ Gewichte | 1.5 ~8 GB / 1.6 ~18 GB | nur falls der Rig-Weg entfällt |
| Frame-Render | **Blender** Eevee / Cycles | GPL | GPU-gebunden | Eevee für Video, Cycles für Stills |

## 3. Hardware-Stufen

| Stufe | GPU | CPU / RAM | Speicher | Leistung |
|---|---|---|---|---|
| **Minimum** | 1x 12-16 GB (RTX 3060 12 GB / 4060 Ti 16 GB) | 8-Kern, 32 GB | 1 TB NVMe | jede Stufe nacheinander; Video nur quantisiert und langsam; FLUX FP8/Q4 |
| **Empfohlen** | 1x 24 GB (RTX 3090 / 4090) | 12-Kern, 64 GB | 2 TB NVMe | komfortabel: LLM + FLUX FP8 + Vision-QA + Blender-Render; kurze Videoclips |
| **Optimal** | 2x 24 GB oder 1x 48 GB (RTX 6000 Ada / A6000) | 16-Kern, 128 GB | 2-4 TB NVMe | parallele Stufen, 3D-Video in höherer Präzision, Folgen im Batch |

**Mindestanforderung in einem Satz:** eine einzelne **12-16-GB-NVIDIA-GPU (CUDA), 32 GB RAM,
~1 TB NVMe** fährt die ganze Kette - Stufe für Stufe. **24 GB sind das komfortable Ziel** (LLM +
FLUX + QA + Render ohne Rangieren). Darüber hinaus geht es nur noch um Durchsatz, nicht um Machbarkeit.

## 4. Durchsatz & Kosten

- **Invest vs. Betrieb.** Eine 24-GB-Karte plus Host (~2-2,5k EUR) kauft die ganze Kette; der
  RunPod-Weg kostet *Cent pro Short*, ist aber variabel und braucht Egress. Lokal tauscht man
  Invest gegen null Grenzkosten und volle Datenkontrolle.
- **Leistung.** Eine 4090-Klasse zieht ~450 W unter Last - ein Folgen-Render dauert Minuten, die
  Energie pro Folge ist also gering.
- **Zeit pro Folge (Schätzung, 24-GB-Stufe):** Render (Eevee, Minuten) + LLM Skript/QA (Sekunden) +
  FLUX-Keyframes (Sekunden je Bild) + Vision-QA (Sekunden je Frame) + TTS + Whisper (Sekunden) →
  **eine Folge vollständig lokal in einstelligen Minuten** GPU-Zeit, ohne Netzwerk-Umweg.

## 5. Der Weg - Stufe für Stufe umstellen

Jeder Schritt ist unabhängig, der externe Fallback bleibt also, bis die lokale Stufe verifiziert ist
(dieselbe Gate-Disziplin wie die Pipeline selbst):

1. **LLM lokal** - Ollama oder llama.cpp + `qwen3:30b-a3b` (Q4). Skript-Erzeugung + Zweitmeinung/Fakten.
2. **Vision-QA lokal** - Ollama + `qwen2.5vl:7b` (Q8). Die vier Pixel-Prüfungen (Stil/Ähnlichkeit,
   Marken/Text, Safe Zones, Kohärenz).
3. **Bild lokal** - ComfyUI + FLUX FP8 (16 GB) oder Q4 GGUF (8-12 GB). Panels + Keyframes.
4. **Render lokal** - Blender 4.5 auf der lokalen GPU (Eevee für Video). Ersetzt Phase 4.
5. **Optional** - Wan 2.2 TI2V-5B für generiertes B-Roll; LatentSync 1.5 für Lip-Sync (falls nicht
   der Mund-Rig-Weg genutzt wird).

TTS und Whisper sind bereits lokal - kein Umstieg nötig.

## 6. Ehrliche Grenzen

- **Videogenerierung ist die Wand.** Komfortables lokales Video braucht **24 GB+**; auf 12-16 GB
  läuft es nur quantisiert und langsam.
- **LatentSync 1.6 braucht ~18 GB** - auf einer 12-GB-Karte ist nur 1.5 realistisch.
- **Unsere lokale ~4-GB-Karte kann Phase 4** nicht sauber - deshalb bleibt RunPod pragmatisch, bis
  die GPU aufgerüstet wird.
- **Determinismus** braucht gepinnte Gewichte + Seeds, sonst ist „lokal" nur eine andere Art Drift.
- Die Werte sind Planungsgrößen, keine Messungen hier; vor dem Hardware-Kauf auf der Zielkarte prüfen.

## Quellen

- Wan 2.2 TI2V-5B VRAM & GPU-Fit - <https://localaimaster.com/blog/wan-vram-requirements-by-gpu>
- FLUX.1 dev VRAM nach Präzision - <https://localaimaster.com/blog/flux-vram-requirements-by-gpu>
- Qwen3-TTS Setup & VRAM - <https://localaimaster.com/blog/qwen3-tts-local-setup>
- Qwen2.5-VL 7B/32B VRAM - <https://local-ai.net/models/qwen2-5-vl-7b>
- Qwen3-30B-A3B VRAM - <https://localmodel.run/model/qwen3-30b-a3b>
- faster-whisper large-v3 VRAM - <https://nexgpu.net/en/models/faster-whisper>
- LatentSync 1.5/1.6 VRAM - <https://cnaps.ai/blog/latentsync-1-6>

## English (short version)

The setup is **hybrid** today: Blender scene building (phases 1-3), the in-house voice clone (TTS)
and the Whisper cross-check run **locally**; only the billed render (phase 4), image generation and
vision QA run externally. **Fully local** therefore covers four stages.

- **LLM (script + QA):** Qwen3-30B-A3B (MoE) Q4_K_M, ~19-21 GB VRAM → one 24 GB card.
- **TTS:** Qwen3-TTS 1.7B, ~4 GB (already local).
- **Image:** FLUX.1-dev - FP8 ~12 GB / FP16 ~24 GB; (FLUX.1-**schnell** Apache-2.0).
- **Vision QA:** Qwen2.5-VL 7B, Q4 ~6 GB / Q8 ~9 GB.
- **Whisper:** faster-whisper large-v3, int8 ~3 GB (already local).
- **3D video (optional):** Wan 2.2 TI2V-5B, Q8 5.4 GB / Q4 3.4 GB, ~9 min per 5 s @720p (4090).
- **Lip sync:** LatentSync 1.5 ~8 GB / 1.6 ~18 GB.

**Minimum requirement:** a single **12-16 GB NVIDIA GPU (CUDA), 32 GB RAM, ~1 TB NVMe** - all
stages, but sequentially. **Comfortable at 24 GB**; beyond that it is throughput only.

**Path (stepwise, fallback stays until verified):** LLM → vision QA → image → local render →
optional video/lip sync. TTS and Whisper are already local.
