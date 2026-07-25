#!/usr/bin/env bash
# Find IP cameras on your local network and probe their RTSP streams.
# Pure macOS built-ins — no nmap needed. Run:  bash scripts/find-cameras.sh
set -euo pipefail

echo "==> Your Mac's IP + subnet"
MYIP=$(ipconfig getifaddr en0 || ipconfig getifaddr en1 || true)
if [ -z "${MYIP:-}" ]; then echo "Could not detect LAN IP (are you on Wi-Fi?)"; exit 1; fi
SUBNET=$(echo "$MYIP" | cut -d. -f1-3)
echo "    Mac IP: $MYIP   subnet: ${SUBNET}.0/24"

echo "==> Pinging every host on the subnet to populate the ARP table (~15s)..."
for i in $(seq 1 254); do ping -c 1 -W 300 "${SUBNET}.$i" >/dev/null 2>&1 & done
wait

echo "==> Devices found:"
arp -a -i en0 2>/dev/null | grep -v incomplete | grep -oE "${SUBNET}\.[0-9]+" | sort -u -t. -k4 -n \
  | grep -v "$MYIP" | tee /tmp/_hosts.txt

echo "==> Probing RTSP (554) / HTTP (80) on each device..."
while read -r ip; do
  for port in 554 80; do
    if nc -z -G 2 "$ip" "$port" >/dev/null 2>&1; then
      echo "    $ip : port $port OPEN"
    fi
  done
done < /tmp/_hosts.txt

echo
echo "==> For any device with 554 OPEN, confirm the stream + resolution with ffprobe."
echo "    (brew install ffmpeg first). Try the common sub/main stream paths:"
echo
echo "    ffprobe -v error -rtsp_transport tcp -show_entries stream=codec_name,width,height \\"
echo "            -of csv=p=0 rtsp://<IP>:554/stream0"
echo "    ffprobe ... rtsp://<IP>:554/stream1"
echo
echo "    If your camera needs a login, use rtsp://user:pass@<IP>:554/..."
echo "    Common paths by brand are listed in docs/02-find-your-camera.md."
echo
echo "==> Grab a single test snapshot to SEE which camera is which:"
echo "    ffmpeg -rtsp_transport tcp -i rtsp://<IP>:554/stream1 -frames:v 1 -update 1 snap.jpg"
