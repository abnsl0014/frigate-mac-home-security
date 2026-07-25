# 02 · Find your camera & its RTSP stream

Goal: end this step with a working RTSP URL (and its resolution) for each camera.

## Step 1 — Discover cameras on the network

```bash
bash scripts/find-cameras.sh
```

This pings every host, lists what responded, and flags which have the **RTSP port
(554)** or **HTTP (80)** open. Cameras almost always have 554 open. Note the IPs.

> **Tip:** Give your camera a **static/reserved IP** in your router's DHCP
> settings. Otherwise its IP can change and Frigate will lose it.

## Step 2 — Confirm the stream and find its resolution

For each candidate IP, probe the stream with `ffprobe`. Cameras usually expose
**two** streams: a low-res **sub-stream** and a high-res **main stream**. You want
both — sub-stream for detection, main stream for recording.

```bash
# Try the common path names; note the width/height each returns
ffprobe -v error -rtsp_transport tcp -show_entries stream=codec_name,width,height \
        -of csv=p=0 rtsp://192.168.1.100:554/stream0
ffprobe ... rtsp://192.168.1.100:554/stream1
```

Example output:
```
hevc,640,480       <- stream0 = sub-stream  -> use for DETECT
hevc,1920,1080     <- stream1 = main stream -> use for RECORD
```

> ⚠️ **The stream numbers are not standardized.** On some cameras `stream1` is the
> *high*-res one (ours was like this!). **Always verify with ffprobe** — don't
> assume "0 = low". Whatever ffprobe reports as the small resolution is your
> detect stream.

### If your camera needs a login

Put credentials in the URL:
```bash
ffprobe ... rtsp://USERNAME:PASSWORD@192.168.1.100:554/stream1
```

### Common RTSP paths by brand

If `stream0`/`stream1` don't work, try these (replace IP/creds):

| Brand | Typical main-stream path |
|-------|--------------------------|
| Hikvision | `/Streaming/Channels/101` (sub: `/102`) |
| Dahua / Amcrest | `/cam/realmonitor?channel=1&subtype=0` (sub: `subtype=1`) |
| Reolink | `/h264Preview_01_main` (sub: `_sub`) |
| TP-Link Tapo | `/stream1` (main), `/stream2` (sub) — needs a camera account set in the Tapo app |
| CP Plus / generic | `/stream0`, `/stream1`, `/live/ch0`, `/11`, `/12` |
| ONVIF (many) | use the vendor app or `onvif` discovery to get the exact path |

A great community reference is the iSpy/Agent DVR camera URL database if your brand
isn't here.

## Step 3 — Eyeball each camera

Grab one frame so you know which physical camera each IP is:

```bash
ffmpeg -rtsp_transport tcp -i rtsp://192.168.1.100:554/stream1 -frames:v 1 -update 1 snap.jpg
open snap.jpg
```

Repeat per camera and label them (living room, driveway, …). You'll use these
labels as the camera **names** in `frigate/config.yml`.

---

✅ You now have, per camera: **IP, sub-stream path + resolution, main-stream path**,
and any credentials. Continue to **[03-frigate-setup.md](03-frigate-setup.md)**.
