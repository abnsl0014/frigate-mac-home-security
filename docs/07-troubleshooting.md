# 07 · Troubleshooting — every trap we hit

These are **real** problems we ran into building this on an Apple Silicon Mac, with
the exact fix. If something's broken, it's probably here.

---

## 🔴 #1 — Camera streams, but nobody is ever detected

**Symptom:** `camera_fps` is ~5, motion works, but `detection_fps` stays 0 and no
`person` events ever fire — no matter how much you walk around. No error anywhere.

**Cause:** In Frigate **0.17, object detection defaults to OFF** per camera.

**Fix:** add `enabled: true` under the camera's `detect:` block:
```yaml
    detect:
      enabled: true      # <-- this line
      width: 640
      height: 480
      fps: 5
```
Confirm: `detection_enabled` should be `True` in
`curl -s localhost:5001/api/stats`. This one silently cost us an hour.

> **Not a bug:** `detection_fps: 0` while the room is **empty** is correct —
> detection only runs when there's motion.

---

## 🔴 #2 — Frigate won't start / port 5000 error

**Symptom:**
```
Error response from daemon: ... bind: address already in use  (0.0.0.0:5000)
```

**Cause:** macOS's **AirPlay Receiver** listens on port 5000 (it's `ControlCenter`).

**Fix (already done in this repo):** publish the UI on **5001** instead
(`"5001:5000"` in `docker-compose.yml`). Access it at `http://localhost:5001`.
Alternatively disable **System Settings → General → AirDrop & Handoff → AirPlay
Receiver**.

---

## 🔴 #3 — "safe mode" / the UI shows zero cameras

**Symptom:** Frigate starts but there are **no cameras**; logs say
`Starting Frigate in safe mode`.

**Cause:** your config failed validation, OR Frigate couldn't migrate it.

**Fix — find the exact bad key:**
```bash
docker compose logs frigate 2>&1 | grep -A 8 "Config Validation Errors"
```
Two migration gotchas that put us in safe mode:

- **Read-only config mount.** If you mount `config.yml:ro`, Frigate can't rewrite
  it during migration and bails. Mount it **writable** (this repo does).
- **Wrong `version:`.** Keep `version: 0.17-0` at the top so it matches the engine
  and doesn't try to migrate.

---

## 🔴 #4 — `record -> retain: Extra inputs are not permitted`

**Symptom:** config invalid, the error points at `record.retain`.

**Cause:** Frigate **0.17 removed `record.retain`**. Older tutorials still use it.

**Fix:** use the new keys:
```yaml
record:
  enabled: true
  continuous:
    days: 1
  alerts:
    retain: { days: 7 }
  detections:
    retain: { days: 7 }
```

---

## 🔴 #5 — Detection view is stretched / detector barely works

**Cause:** `detect.width`/`detect.height` don't match your **sub-stream's** actual
resolution.

**Fix:** ffprobe the sub-stream (docs/02) and set the exact width/height. Also
remember the sub/main stream numbers may be **swapped** on your camera — detect on
whichever stream is *low* resolution.

---

## 🔴 #6 — High CPU / Mac runs hot

**Cause:** Decoding **H.265 (HEVC)** in software is the real CPU cost — Docker's
macOS VM can't hardware-decode. Detecting on the full-res stream makes it worse.

**Fix:**
- Detect on the **low-res sub-stream** (this repo does).
- Keep `detect.fps` low (5 is plenty).
- Check load: `docker stats frigate`. ~60% of one core per camera is normal.
- For 3+ cameras, consider a dedicated mini-PC (optionally with a Coral TPU) — but
  note **Coral USB passthrough is unreliable on Docker Desktop for Mac**.

---

## 🔴 #7 — Phone push never arrives / `latin-1 codec` error

**Symptom (notifier log):**
```
[notify] ntfy push failed: 'latin-1' codec can't encode character '—' ...
```

**Cause:** HTTP headers must be latin-1. A Unicode char (em dash `—`, curly quote,
emoji) in the notification **Title/Message** breaks the request.

**Fix (already done):** keep title/message **plain ASCII**. If you edit
`notify.py`, don't add fancy punctuation to the headers.

**Other push failures:** phone on the same Wi-Fi? ntfy server URL exactly
`http://<mac-ip>:8080`? Topic string identical on phone and in `docker-compose.yml`?

---

## 🔴 #8 — Vision-LLM: Frigate can't reach Ollama

**Symptom:** GenAI enabled but no descriptions; logs show connection refused to
Ollama.

**Causes & fixes:**
- Ollama must run **natively on the Mac**, not in Docker (it needs the GPU).
  Verify: `curl http://localhost:11434/api/tags`.
- From inside the container, use **`host.docker.internal`**, not `localhost`:
  `base_url: http://host.docker.internal:11434`.
- The model must be **pulled** first: `ollama pull qwen2.5-vl:7b`, and the config
  `model:` must exactly match `ollama list`.
- Slow/swapping? The model is too big for RAM — use a smaller one (docs/05 table).

---

## 🔴 #9 — Camera disappears after a while

**Cause:** the camera's DHCP lease changed its IP.

**Fix:** reserve a **static IP** for the camera in your router.

---

## Handy diagnostic commands

```bash
# Container health
docker compose ps
docker stats --no-stream

# Frigate logs (filtered)
docker compose logs frigate 2>&1 | grep -iE "error|safe mode|camera|genai"

# Is the camera streaming + detection on?
curl -s localhost:5001/api/stats | python3 -m json.tool | grep -A6 living_room

# Recent events
curl -s "localhost:5001/api/events?limit=5" | python3 -m json.tool

# Live detect frame with motion + boxes
open "http://localhost:5001/api/living_room/latest.jpg?bbox=1&motion=1&regions=1"

# Watch MQTT (what Frigate is publishing right now)
docker exec mosquitto mosquitto_sub -h localhost -v -t 'frigate/#'

# Full reset (keeps your config, wipes recordings/DB)
docker compose down && rm -rf storage/* && docker compose up -d
```

---

Still stuck? The [Frigate docs](https://docs.frigate.video/) and the Frigate
GitHub Discussions are excellent. Include your `config.yml` and the output of
`docker compose logs frigate`.
