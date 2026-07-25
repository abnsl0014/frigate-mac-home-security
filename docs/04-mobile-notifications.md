# 04 · Phone push notifications (ntfy)

We use **ntfy** — a free, open-source push service. This repo runs your **own**
ntfy server in Docker, so alerts and snapshots never touch anyone else's cloud.

## How it works

```
Frigate detects person → MQTT event → notifier (this repo) → your ntfy server → 📱 phone
```

The `notifier` container is already running (it came up with `docker compose up`).

## Step 1 — Install the ntfy app

- iOS: App Store → **ntfy**
- Android: Play Store or F-Droid → **ntfy**

## Step 2 — Point the app at YOUR server

The default app talks to the public `ntfy.sh`. You want your local server:

1. In the app: **Settings → Default server** (or, when adding a subscription,
   choose **"Use another server"**).
2. Enter: `http://<YOUR-MAC-LAN-IP>:8080`
   (the same IP you put in `NTFY_BASE_URL`, e.g. `http://192.168.1.50:8080`)
3. **Subscribe** to your topic — the exact `NTFY_TOPIC` string from
   `docker-compose.yml`.

> **Same Wi-Fi requirement:** your local ntfy server is only reachable on your LAN.
> The phone gets alerts while on home Wi-Fi. To receive them **away from home**,
> see "Remote access" below.

## Step 3 — Test the whole path

Fire a fake event without waiting for a real person:

```bash
docker exec mosquitto mosquitto_pub -h localhost -t frigate/events \
  -m '{"type":"new","after":{"camera":"living_room","label":"person","current_zones":["TEST"]}}'
```

Within a couple seconds your phone should buzz with **"Person detected -
living_room"**. Confirm in the notifier log:

```bash
docker compose logs --tail 5 notifier
# -> [notify] pushed: Person detected - living_room / ...
```

Then do the real test: **walk in front of the camera.**

## Troubleshooting the push

| Symptom | Fix |
|---------|-----|
| Test push not received | Phone on same Wi-Fi? Server URL exactly `http://<mac-ip>:8080`? Topic string matches exactly? |
| notifier log says `'latin-1' codec can't encode` | Non-ASCII char in the title/message. Keep them plain ASCII (already fixed in this repo). |
| Push arrives but no image | The Mac's LAN IP in `NTFY_BASE_URL` is wrong, or the phone can't reach it. |
| Nothing in notifier log on real detection | Detection isn't firing — go back to docs/03 step 4 (usually `detect.enabled`). |

## Remote access (optional, away-from-home alerts)

Your ntfy server is LAN-only by default. To get alerts anywhere, either:

- **Tailscale** (recommended, free): install on the Mac and phone; point the ntfy
  app at the Mac's Tailscale IP. Encrypted, no ports exposed to the internet.
- A reverse proxy / Cloudflare Tunnel if you know what you're doing.

Do **not** just port-forward ntfy to the public internet without auth.

---

✅ Getting real push alerts? You have a working security system. Continue to the
**optional** vision-LLM in **[05-local-vision-llm.md](05-local-vision-llm.md)**,
or to **[06-tuning-zones-and-alerts.md](06-tuning-zones-and-alerts.md)** to reduce
false alerts and add cameras.
