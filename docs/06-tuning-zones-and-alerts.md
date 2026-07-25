# 06 · Tuning: zones, time rules, and more cameras

Basic detection alerts on **any** person, any time — noisy for a lived-in home.
Here's how to make it useful.

## Draw a precise zone

The starter config uses a big rectangle. Draw a real one in the UI:

1. **http://localhost:5001 → Settings → Mask & Zone Editor**
2. Select your camera, add/edit the `room` zone, click to place polygon points
   around the area that actually matters (e.g. the doorway + floor, not the
   ceiling/windows).
3. Save — it writes the coordinates back into `frigate/config.yml`.

Only people **inside the zone** count, which cuts false alerts from reflections,
TVs, and things happening outside a window.

## Reduce false positives

In `frigate/config.yml`, under the camera or globally:

```yaml
objects:
  track:
    - person
  filters:
    person:
      min_score: 0.6         # ignore low-confidence detections
      threshold: 0.7         # confidence needed to confirm a tracked person
      min_area: 2000         # ignore tiny blobs (pixels, in detect resolution)
```

Use **motion masks** (same editor) to permanently ignore always-moving regions:
a spinning fan, a busy street through a window, or the camera's own **timestamp
overlay** (a common false-motion source).

## "Only alert at night / when away" (time rules)

Frigate itself doesn't do time-of-day alert logic, but you have two easy options:

**Option A — filter in the notifier (simplest).** The `notifier` already sees every
event. Add an hours check in `notifier/notify.py` `push()`:

```python
import datetime
hour = datetime.datetime.now().hour
if 7 <= hour < 22:      # daytime: stay quiet
    return
```
Rebuild: `docker compose up -d --build notifier`.

**Option B — an "away" switch.** Publish a retained MQTT flag (`home/away`) from a
phone shortcut / Home Assistant, and have the notifier only push when "away". Ask
if you want this wired up.

## Add more cameras

Repeat the docs/02 discovery for each camera, then add a block under `cameras:` in
`frigate/config.yml` — same shape as the first:

```yaml
  driveway:
    ffmpeg:
      inputs:
        - path: rtsp://192.168.1.188:554/stream0
          roles: [detect]
        - path: rtsp://192.168.1.188:554/stream1
          roles: [record]
    detect:
      enabled: true
      width: 640
      height: 480
      fps: 5
    objects:
      track: [person, car]        # driveways want cars too
    zones:
      drive:
        coordinates: ...
        objects: [person]
```

- Bump `shm_size` in `docker-compose.yml` by ~128 MB per extra camera.
- Watch CPU: `docker stats frigate`. On an Apple Silicon Mac, ~2 cameras on CPU
  detection is comfortable; more may need lower fps or a dedicated box.
- To alert on multiple cameras, either run a notifier per camera or generalize
  `notify.py` to accept a list (drop the `CAMERA` filter).

## Alert only on *suspicious* events (needs docs/05)

If you enabled `review.genai`, Frigate publishes review items with a **severity**
to `frigate/reviews`. Point the notifier at that topic and push only when severity
is elevated — so you get "possible intrusion" alerts, not "someone walked through
the living room at 7pm" alerts. Ask if you want this variant of `notify.py`.

---

Anything misbehaving? → **[07-troubleshooting.md](07-troubleshooting.md)**.
