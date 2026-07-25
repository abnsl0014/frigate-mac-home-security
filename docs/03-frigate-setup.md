# 03 · Configure & launch Frigate

Now wire your camera into Frigate and confirm it actually detects people.

## Step 1 — Edit `frigate/config.yml`

Open it and change every `EDIT ME` line for your camera (from docs/02):

- **Camera name** (`living_room:`) — rename to whatever you like; remember it.
- **`detect` input `path`** — your **sub-stream** URL (the low-res one).
- **`record` input `path`** — your **main-stream** URL (the high-res one).
- **`detect.width` / `detect.height`** — must match your **sub-stream** resolution
  from ffprobe. A mismatch causes stretched/blank detection.
- Add credentials to the URLs if your camera needs them:
  `rtsp://user:pass@IP:554/...`

**Do not remove these three lines — they are the ones people get wrong:**

```yaml
version: 0.17-0        # must match Frigate's major.minor
...
    detect:
      enabled: true    # 0.17 defaults this to FALSE — nothing works without it
```

## Step 2 — Edit `docker-compose.yml`

- **`NTFY_BASE_URL`** — set to this Mac's LAN IP, e.g. `http://192.168.1.50:8080`.
  Find it: `ipconfig getifaddr en0`.
- **`NTFY_TOPIC`** (in the `notifier` service) — set a long random string. Anyone
  who knows it can read your alerts. Use the **same** value on your phone later.
- **`CAMERA`** (in the `notifier` service) — must equal your camera's name from
  the config, e.g. `living_room`.

## Step 3 — Launch

```bash
docker compose up -d          # first run pulls ~2 GB (Frigate image) + builds notifier
docker compose ps             # all four containers should be "Up"
docker compose logs -f frigate
```

Open the UI: **http://localhost:5001** (remember: **5001**, not 5000).

> On first boot Frigate prints an auto-generated admin password in the logs (for
> the TLS UI on :8971). For local use you can just use the unauthenticated UI on
> :5001.

## Step 4 — Verify it's actually working

Frigate is quiet by design, so verify with these checks rather than guessing.

**A) Is the camera streaming?**
```bash
curl -s http://localhost:5001/api/stats \
 | python3 -c 'import sys,json;c=json.load(sys.stdin)["cameras"]["living_room"];print("camera_fps",c["camera_fps"],"detection_enabled",c["detection_enabled"])'
```
Expect `camera_fps ~5` and **`detection_enabled True`**. If detection is `False`,
you missed `detect: enabled: true` — fix it and `docker compose restart frigate`.

> **`detection_fps: 0` when the room is empty is NORMAL.** Detection only runs when
> there's motion. It is *not* a sign anything is broken.

**B) Does it detect a person?** Walk in front of the camera, then:
```bash
curl -s "http://localhost:5001/api/events?limit=3" \
 | python3 -c 'import sys,json;[print(e["label"],round(e["top_score"],2),e["zones"]) for e in json.load(sys.stdin)]'
```
You should see a `person` event with a score and your zone. You can also watch it
live in the UI (the event pops up under **Review / Explore**).

**C) Watch the live detect view** (with motion + boxes drawn):
```
http://localhost:5001/api/living_room/latest.jpg?bbox=1&motion=1&regions=1
```

## If it booted into "safe mode" / shows no cameras

That means your config is invalid. Find the exact error:
```bash
docker compose logs frigate 2>&1 | grep -A 8 "Config Validation Errors"
```
Fix the reported key (see [07-troubleshooting.md](07-troubleshooting.md) for the
common ones), then `docker compose restart frigate`.

---

✅ Once you get a `person` event, continue to
**[04-mobile-notifications.md](04-mobile-notifications.md)**.
