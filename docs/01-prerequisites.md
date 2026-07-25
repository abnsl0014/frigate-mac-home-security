# 01 · Prerequisites

You need three things installed on the Mac, plus a camera on your network.

## 1. Homebrew (package manager)

If you don't have it:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Verify: `brew --version`

## 2. Docker Desktop

Frigate, MQTT, ntfy, and the notifier all run in Docker.

```bash
brew install --cask docker
```

Then **launch Docker Desktop from Applications and wait for the whale icon** in
the menu bar to stop animating. First launch asks for permissions — allow them.

Verify the daemon is up:

```bash
docker info        # should print server info, not an error
docker version     # Server section should be present
```

> **Apple Silicon note:** Docker Desktop runs Linux containers inside a
> lightweight VM. That VM **cannot access the Mac's GPU or Neural Engine**, so
> Frigate's detector runs on CPU. That's fine for 1–2 cameras. (It's also why the
> optional vision-LLM in docs/05 runs *natively*, not in Docker.)

### Give Docker enough memory

Docker Desktop → **Settings → Resources**. For basic detection, 4 GB is fine.
**If you plan to enable the vision-LLM, this is separate** — the model runs on the
host, not in Docker — but still make sure the Mac itself has 16 GB+.

## 3. ffmpeg (for finding/testing cameras)

Used by the discovery script to probe streams and grab test snapshots.

```bash
brew install ffmpeg
```

Verify: `ffprobe -version`

## 4. A camera on your network

- Plugged in / on Wi-Fi, on the **same network** as the Mac.
- **RTSP enabled.** Most cameras have it on by default; some (e.g. TP-Link Tapo)
  require you to create a "camera account" in the vendor app first, or toggle
  "Local/RTSP" on. Check your brand — see docs/02.
- Know (or be ready to find) its **IP address** and, if set, its
  **RTSP username/password**.

---

✅ When `docker info` works and `ffprobe -version` prints a version, continue to
**[02-find-your-camera.md](02-find-your-camera.md)**.
