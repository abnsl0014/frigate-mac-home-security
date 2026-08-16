#!/usr/bin/env python3
"""Bridge: Frigate MQTT events -> ntfy phone push.

Listens for:
  - frigate/events
  - frigate/tracked_object_update

When a new person event starts, waits briefly for Frigate's
AI description from the Ollama/GenAI pipeline, then sends
the description to ntfy.

Everything stays on the local network.
"""

import json
import os
import time

import paho.mqtt.client as mqtt
import requests


MQTT_HOST = os.environ.get("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))

FRIGATE_URL = os.environ.get(
    "FRIGATE_URL",
    "http://frigate:5000",
)

NTFY_URL = os.environ.get(
    "NTFY_URL",
    "http://ntfy:80",
)

NTFY_TOPIC = os.environ.get(
    "NTFY_TOPIC",
    "change-me",
)

CAMERA = os.environ.get(
    "CAMERA",
    "living_room",
)

# Minimum time between notifications.
COOLDOWN_S = int(
    os.environ.get("COOLDOWN_S", "30")
)

# How long to wait for Frigate's AI description.
AI_WAIT_S = int(
    os.environ.get("AI_WAIT_S", "15")
)

_last_push = 0.0

# event_id -> event information
_pending_events = {}


def send_notification(
    camera: str,
    description: str | None = None,
    zones=None,
):
    """Send notification to ntfy."""

    global _last_push

    now = time.time()

    # Debounce notifications.
    if now - _last_push < COOLDOWN_S:
        print(
            "[notify] notification skipped due to cooldown",
            flush=True,
        )
        return

    _last_push = now

    zones = zones or []

    where = ", ".join(zones) if zones else camera
    current_time = time.strftime("%H:%M:%S")

    if description:
        message = (
            f"Activity: {description}\n"
            f"Zone: {where}\n"
            f"Time: {current_time}"
        )
    else:
        message = (
            f"A person appeared.\n"
            f"Zone: {where}\n"
            f"Time: {current_time}"
        )

    title = f"Person detected - {camera}"

    print(
        f"[notify] sending notification:\n{message}",
        flush=True,
    )

    url = f"{NTFY_URL}/{NTFY_TOPIC}"

    try:
        # IMPORTANT:
        # The notification text is sent in the HTTP BODY.
        # Do NOT put multiline text in the Message HTTP header.
        response = requests.post(
            url,
            data=message.encode("utf-8"),
            headers={
                "Title": title,
                "Priority": "high",
                "Tags": "rotating_light",
            },
            timeout=10,
        )

        response.raise_for_status()

        print(
            f"[notify] ntfy push successful: "
            f"{response.status_code}",
            flush=True,
        )

    except Exception as e:
        print(
            f"[notify] ntfy push failed: {e}",
            flush=True,
        )


def wait_for_ai_description(
    event_id: str,
    camera: str,
    zones,
):
    """Wait for Frigate to publish the AI description."""

    print(
        f"[notify] waiting for AI description for {event_id}",
        flush=True,
    )

    deadline = time.time() + AI_WAIT_S

    while time.time() < deadline:

        event = _pending_events.get(event_id)

        if event:
            description = event.get("description")

            if description:
                print(
                    f"[notify] AI description received: "
                    f"{description}",
                    flush=True,
                )

                send_notification(
                    camera=camera,
                    description=description,
                    zones=zones,
                )

                _pending_events.pop(
                    event_id,
                    None,
                )

                return

        time.sleep(0.5)

    # AI description didn't arrive in time.
    print(
        f"[notify] AI description timeout for {event_id}",
        flush=True,
    )

    send_notification(
        camera=camera,
        description=None,
        zones=zones,
    )

    _pending_events.pop(
        event_id,
        None,
    )


def on_connect(
    client,
    userdata,
    flags,
    reason_code,
    properties=None,
):
    """Connect to MQTT and subscribe to Frigate topics."""

    print(
        f"[notify] connected to MQTT ({reason_code})",
        flush=True,
    )

    client.subscribe("frigate/events")

    print(
        "[notify] subscribed to frigate/events",
        flush=True,
    )

    client.subscribe("frigate/tracked_object_update")

    print(
        "[notify] subscribed to "
        "frigate/tracked_object_update",
        flush=True,
    )


def on_message(client, userdata, msg):
    """Process incoming MQTT messages."""

    try:
        payload = json.loads(
            msg.payload.decode("utf-8")
        )
    except Exception as e:
        print(
            f"[notify] invalid MQTT JSON: {e}",
            flush=True,
        )
        return

    # ---------------------------------------------------------
    # AI DESCRIPTION
    # ---------------------------------------------------------

    if msg.topic == "frigate/tracked_object_update":

        if payload.get("type") != "description":
            return

        event_id = payload.get("id")
        description = payload.get("description")
        camera = payload.get(
            "camera",
            CAMERA,
        )

        if not event_id or not description:
            return

        print(
            f"[notify] tracked_object_update: "
            f"{payload}",
            flush=True,
        )

        _pending_events[event_id] = {
            "description": description,
            "camera": camera,
        }

        print(
            f"[notify] AI description received: "
            f"{description}",
            flush=True,
        )

        return

    # ---------------------------------------------------------
    # FRIGATE PERSON EVENT
    # ---------------------------------------------------------

    if msg.topic == "frigate/events":

        if payload.get("type") != "new":
            return

        after = payload.get(
            "after",
            {},
        )

        if after.get("label") != "person":
            return

        camera = after.get(
            "camera",
            CAMERA,
        )

        if camera != CAMERA:
            return

        event_id = after.get("id")

        if not event_id:
            print(
                "[notify] person event has no event ID",
                flush=True,
            )
            return

        zones = (
            after.get("current_zones")
            or after.get("entered_zones")
            or []
        )

        print(
            f"[notify] person event on "
            f"{camera} "
            f"event_id={event_id} "
            f"zones={zones}",
            flush=True,
        )

        # Store event so the description MQTT message
        # can be matched to it.
        if event_id not in _pending_events:
            _pending_events[event_id] = {
                "description": None,
                "camera": camera,
            }

        # Wait for AI in a separate thread so MQTT
        # processing isn't blocked.
        import threading

        thread = threading.Thread(
            target=wait_for_ai_description,
            args=(
                event_id,
                camera,
                zones,
            ),
            daemon=True,
        )

        thread.start()


def main():
    """Start MQTT client."""

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2
    )

    client.on_connect = on_connect
    client.on_message = on_message

    while True:
        try:
            client.connect(
                MQTT_HOST,
                MQTT_PORT,
                keepalive=60,
            )

            break

        except Exception as e:
            print(
                f"[notify] MQTT connect retry ({e})",
                flush=True,
            )

            time.sleep(3)

    client.loop_forever()


if __name__ == "__main__":
    main()
