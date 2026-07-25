#!/usr/bin/env python3
"""Bridge: Frigate MQTT events -> ntfy phone push (with snapshot).

Listens on Frigate's `frigate/events` MQTT topic. When a NEW `person` event
starts on the configured camera, it downloads the current snapshot from Frigate
and pushes it to a self-hosted ntfy topic so it lands on the phone. Everything
stays on the local network.
"""
import json
import os
import time

import paho.mqtt.client as mqtt
import requests

MQTT_HOST = os.environ.get("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
FRIGATE_URL = os.environ.get("FRIGATE_URL", "http://frigate:5000")
NTFY_URL = os.environ.get("NTFY_URL", "http://ntfy:80")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "change-me")
CAMERA = os.environ.get("CAMERA", "living_room")

# Debounce: at most one push per this many seconds.
COOLDOWN_S = int(os.environ.get("COOLDOWN_S", "30"))
_last_push = 0.0


def push(label: str, camera: str, zones):
    global _last_push
    now = time.time()
    if now - _last_push < COOLDOWN_S:
        return
    _last_push = now

    where = ", ".join(zones) if zones else camera
    # IMPORTANT: HTTP headers must be latin-1 encodable. Do NOT use fancy Unicode
    # (em dashes, curly quotes, emoji) in Title/Message — it raises
    # "'latin-1' codec can't encode character" and the push silently fails.
    title = f"Person detected - {camera}"
    message = f"A person appeared ({where}) at {time.strftime('%H:%M:%S')}."

    img = None
    try:
        r = requests.get(f"{FRIGATE_URL}/api/{camera}/latest.jpg", timeout=5)
        if r.ok and r.content:
            img = r.content
    except Exception as e:
        print(f"[notify] snapshot fetch failed: {e}", flush=True)

    url = f"{NTFY_URL}/{NTFY_TOPIC}"
    try:
        if img:
            requests.put(
                url,
                data=img,
                headers={
                    "Title": title,
                    "Message": message,
                    "Filename": "snapshot.jpg",
                    "Priority": "high",
                    "Tags": "rotating_light",
                },
                timeout=5,
            )
        else:
            requests.post(
                url,
                data=message.encode("utf-8"),
                headers={"Title": title, "Priority": "high", "Tags": "rotating_light"},
                timeout=5,
            )
        print(f"[notify] pushed: {title} / {message}", flush=True)
    except Exception as e:
        print(f"[notify] ntfy push failed: {e}", flush=True)


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[notify] connected to MQTT ({reason_code}); subscribing frigate/events", flush=True)
    client.subscribe("frigate/events")


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except Exception:
        return

    # Frigate event: {"type": "new|update|end", "before": {...}, "after": {...}}
    if payload.get("type") != "new":
        return
    after = payload.get("after", {})
    if after.get("label") != "person":
        return
    if after.get("camera") != CAMERA:
        return

    zones = after.get("current_zones") or after.get("entered_zones") or []
    print(f"[notify] person event on {after.get('camera')} zones={zones}", flush=True)
    push("person", after.get("camera", CAMERA), zones)


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            break
        except Exception as e:
            print(f"[notify] MQTT connect retry ({e})", flush=True)
            time.sleep(3)
    client.loop_forever()


if __name__ == "__main__":
    main()
