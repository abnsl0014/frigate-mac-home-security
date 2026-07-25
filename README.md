# Frigate Home Security on a Mac 🏠🎥

Turn any IP camera into a **private, local AI security system** on a Mac — person
detection, event recording, phone push-notifications, and an optional **local
vision-LLM** that describes what people are doing and flags suspicious behavior
(burglary, theft, loitering). **No cloud, no subscription — every frame stays on
your own network.**

Built and battle-tested on an Apple Silicon Mac. This repo exists because setting
Frigate up on macOS has a bunch of non-obvious traps — they're all documented here
so you don't lose the hours we did.

---

## What you get

- 🎥 **Live view + recording** of your IP camera(s)
- 🧠 **AI person detection** (only records/alerts when it matters)
- 📱 **Phone push notifications** with a snapshot, fully self-hosted (ntfy)
- 🗺️ **Zones + rules** — e.g. "alert if a person is in the living room"
- 🤖 **Optional local vision-LLM** — plain-English event descriptions +
  automatic threat scoring (needs a high-RAM Mac; see docs/05)
- 🔒 **100% local** — nothing is sent to any cloud service

## Architecture

```
 IP Camera ──RTSP──► Frigate (Docker) ──► motion ──► AI detector ──► zones/events
                          │                                              │
                          ├── records 1080p clip                         │
                          └── publishes event to MQTT ───► notifier ───► ntfy ───► 📱 phone
                                                                │
        (optional) event snapshot ──► Ollama vision-LLM (native) ──► description + threat level
```

The heavy AI filter chain is: **motion (cheap CPU) gates the neural detector
(expensive) gates tracking/events**. Detection only runs when something moves, so
one camera barely taxes the machine.

## The stack

| Component | Role | Runs in |
|-----------|------|---------|
| **Frigate** | ingest, detection, recording, web UI | Docker |
| **Mosquitto** | MQTT event bus | Docker |
| **ntfy** | self-hosted phone push | Docker |
| **notifier** | Frigate event → ntfy bridge (in this repo) | Docker |
| **Ollama** *(optional)* | local vision-LLM | **natively on the Mac** (needs GPU) |

---

## 🚀 Quick start (about 30 minutes)

Follow the docs **in order** — each builds on the last:

1. **[docs/01-prerequisites.md](docs/01-prerequisites.md)** — install Docker Desktop, ffmpeg, Homebrew
2. **[docs/02-find-your-camera.md](docs/02-find-your-camera.md)** — locate your camera + get its RTSP URL
3. **[docs/03-frigate-setup.md](docs/03-frigate-setup.md)** — configure & launch Frigate, confirm detection
4. **[docs/04-mobile-notifications.md](docs/04-mobile-notifications.md)** — set up the ntfy app on your phone
5. **[docs/05-local-vision-llm.md](docs/05-local-vision-llm.md)** — *(optional)* add the local vision-LLM layer
6. **[docs/06-tuning-zones-and-alerts.md](docs/06-tuning-zones-and-alerts.md)** — draw zones, add time/away rules, more cameras
7. **[docs/07-troubleshooting.md](docs/07-troubleshooting.md)** — **every trap we hit, with the fix** — read this if anything breaks

### TL;DR for the impatient

```bash
# 0. Prereqs: Docker Desktop running, ffmpeg installed (see docs/01)
bash scripts/find-cameras.sh          # discover your camera's IP + stream

# 1. Edit two files with your details (see docs/02 + docs/03):
#    - frigate/config.yml   -> camera IP, stream paths, resolution  (look for "EDIT ME")
#    - docker-compose.yml   -> this Mac's LAN IP + a random ntfy topic

# 2. Launch
docker compose up -d
docker compose logs -f frigate        # watch it connect to the camera

# 3. Open the UI
open http://localhost:5001            # NOTE: 5001, not 5000 (macOS uses 5000)

# 4. Set up your phone (docs/04), then walk in front of the camera.
```

## ⚠️ Top 3 things first-timers get wrong

These are covered in detail in [docs/07-troubleshooting.md](docs/07-troubleshooting.md),
but they cause 90% of "it doesn't work":

1. **`detect: enabled: true` is required.** Frigate 0.17 defaults object detection
   to **off**. Without it, motion fires but nobody is ever detected. No error — it
   just silently does nothing.
2. **Use port 5001, not 5000.** macOS's AirPlay Receiver squats on 5000, so Frigate
   can't bind it. We map the UI to 5001.
3. **Don't mount the config read-only, and set `version: 0.17-0`.** Otherwise
   Frigate can't migrate it on boot and boots into "safe mode" with no cameras.

## Requirements

- A Mac (Apple Silicon or Intel) that stays **powered on 24/7**
- An IP camera that supports **RTSP** (nearly all do)
- ~8 GB RAM for basic detection; **16 GB+ recommended if you enable the vision-LLM**
- Docker Desktop

## License

MIT — do whatever you like. No warranty.
