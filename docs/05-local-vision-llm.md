# 05 · Local vision-LLM layer (optional)

This adds the "**what is this person doing, and is it suspicious?**" layer —
entirely locally. Frigate sends each event's snapshots to a local vision model and
gets back:

- a **plain-English description** ("person walked to the TV unit, picked up an
  object, moved toward the door"),
- **semantic search** over events ("show me anyone *taking something*"),
- an automatic **threat level** (0 normal / 1 suspicious / 2 critical) via
  Frigate's built-in security prompt (`review.genai`).

Everything runs on the Mac. No cloud, no API key, no data leaves your network.

## ⚠️ Hardware reality — read this first

The vision model is the heavy part.

| Model | ~RAM needed | Quality | Notes |
|-------|-------------|---------|-------|
| `moondream` | ~2–3 GB | basic | fits on 8 GB Macs (tight), fast |
| `llava:7b` | ~5–6 GB | good | solid default |
| **`qwen2.5-vl:7b`** | ~6–7 GB | **best 7B** | **recommended** on a 16 GB+ Mac |
| `llava:13b` | ~10–12 GB | better | needs 24 GB+ |

- **Docker's macOS VM cannot use the GPU**, so the model must run **natively via
  Ollama on the Mac host**, where it uses the Apple Silicon **Metal GPU** and the
  unified memory. Frigate (in Docker) reaches it via `host.docker.internal`.
- **CPU-only inference is impractically slow** — you need Apple Silicon (Metal) or
  an Nvidia GPU. On an 8 GB Mac, only `moondream` realistically fits alongside
  Frigate. **Use a 16 GB+ Mac for the 7B models** (this repo assumes you will).
- The LLM runs **only on event end**, not per frame, so a few seconds of latency
  per event is fine and doesn't slow detection.

## Step 1 — Install Ollama natively (NOT in Docker)

```bash
brew install ollama
brew services start ollama          # runs Ollama in the background on :11434
# or just:  ollama serve
```

Verify: `curl http://localhost:11434/api/tags` returns JSON.

## Step 2 — Pull a vision model

Frigate does **not** download the model for you. Pull it first:

```bash
ollama pull qwen2.5-vl:7b       # recommended on 16 GB+
# or:  ollama pull llava:7b
# or (8 GB Mac):  ollama pull moondream
```

Quick sanity check the model works:
```bash
ollama run qwen2.5-vl:7b "Describe what you would look for to spot a burglar."
```

## Step 3 — Enable GenAI in `frigate/config.yml`

Uncomment the vision-LLM block at the bottom of the config (it's pre-written).
Set the `model:` to whatever you pulled. Key points:

```yaml
semantic_search:
  enabled: true                 # required for descriptions to be searchable

genai:
  provider: ollama
  base_url: http://host.docker.internal:11434   # the Mac host, from inside Docker
  model: qwen2.5-vl:7b

objects:
  genai:
    enabled: true
    objects:
      - person

review:
  genai:
    enabled: true               # automatic threat-level scoring
    alerts: true
```

> `host.docker.internal` is a special hostname Docker Desktop resolves to the Mac
> itself. That's how the container calls Ollama running on the host.

## Step 4 — Restart Frigate and confirm

```bash
docker compose restart frigate
docker compose logs -f frigate | grep -i genai
```

First run downloads the embedding model for semantic search (one-time). Then walk
in front of the camera, wait for the event to **end**, and check:

- **UI → Explore**: click the event — you'll see a generated **Description**.
- **Search**: use the **Description** search type to find events by meaning.
- **Review**: alerts now carry a threat level from `review.genai`.

Verify Ollama is actually being hit:
```bash
docker compose logs frigate 2>&1 | grep -i "genai\|ollama\|description"
# and watch Ollama's own load:
ollama ps            # shows the model loaded in memory while it's working
```

## Step 5 (optional) — Alert only on suspicious events

Once descriptions/threat-levels work, you can make the phone push fire **only**
when Frigate's review flags a higher severity, instead of on every person. That's
a small change to the `notifier` (subscribe to `frigate/reviews` and filter on
severity) — see the note at the end of docs/06.

## Tuning the prompt

The `objects.genai.prompt` and `review.genai` prompts drive quality. Edit them to
match your home (e.g. "the driveway is ours; delivery people in daytime are
normal"). Frigate ships a strong default security prompt for `review.genai` that
already scores intrusion/theft/loitering — start there.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| No descriptions appear | `semantic_search.enabled: true` set? Model **pulled**? `ollama ps` shows it? |
| Frigate can't reach Ollama | Ollama running on host (`curl localhost:11434/api/tags`)? Using `host.docker.internal`, not `localhost`, in the config? |
| Very slow / Mac swaps hard | Model too big for RAM. Drop to a smaller model. On 8 GB use `moondream` only. |
| `model not found` in logs | The `model:` name must exactly match `ollama list`. |

---

✅ Continue to **[06-tuning-zones-and-alerts.md](06-tuning-zones-and-alerts.md)**.
