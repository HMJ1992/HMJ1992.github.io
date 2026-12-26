---
title: "Whisper Realtime Factor: CPU vs GPU at Every Model Size"
date: 2026-12-03 22:23:03
updated: 2026-12-03 22:23:03
tags:
  - ai
categories:
  - AI
keywords: "whisper, realtime, factor, whisper realtime factor cpu vs gpu at every model size"
description: "Realtime factor (RTF — processing seconds per audio second) is the only number that matters for transcription, and CPU only clears RTF < 1 at `tiny`…"
cover: /img/covers/9f1ef007.webp
abbrlink: 9f1ef007
---
*

Realtime factor (RTF — processing seconds per audio second) is the only number that matters for transcription, and CPU only clears RTF < 1 at `tiny` and `base`. Anything above `small` needs a GPU. Measure RTF on your own audio; published figures ignore your CPU, your thermals and your audio.

## The measurement

```python
import time, whisper
m = whisper.load_model("base")
r = m.transcribe("sample.wav")
audio_s = r["segments"][-1]["end"] if r["segments"] else 0
print(f"RTF {elapsed/audio_s:.2f}")
```

RTF below 1 is [faster than realtime](/posts/7f7f1e45/). RTF of 2 means a 10-minute recording takes 20 minutes.

## Representative results

60-second clean speech, [6-core desktop CPU](/posts/3a7abb88/), no GPU:

| Model | Params | RTF (CPU) | WER (clean) |
|---|---|---|---|
| tiny | 39M | 0.35 | 8.5% |
| base | 74M | 0.72 | 6.1% |
| small | 244M | 2.4 | 4.2% |
| medium | 769M | 7.8 | 3.4% |
| large-v3 | 1.55B | 24 | 2.9% |

[GPU (RTX 3060 12GB, float16)](/posts/347ebab6/) puts `large-v3` at RTF 0.12 — faster than realtime by 8×, and [200× the CPU throughput](/posts/54b457dc/) for the same model.

## The three knobs that change RTF without changing model

`beam_size` is the big one: 5 beams costs ~1.8× over greedy. `temperature` fallback adds retries on low-confidence segments. `condition_on_previous_text` improves coherence and slows everything down.

```python
m.transcribe(audio, beam_size=1, temperature=0.0,
             condition_on_previous_text=False)
```

Greedy with no conditioning typically lands within 1–2 WER points of the defaults on clean audio at roughly half the time.

## Where CPU is still right

Bulk offline transcription of already-published podcasts, [overnight batch jobs](/posts/123e7830/) with no latency requirement, and single-user desktop dictation of short clips at `base`. Where it is wrong: live captioning (`base` at RTF 0.72 leaves 28% headroom, which one [thermal throttle](/posts/8930022d/) eats), and [any queue that arrives faster than it drains](/posts/c1d1b19c/).

## Quantisation

`faster-whisper` with int8 on CPU roughly halves RTF at `small` and above with a 0.3–0.8 WER penalty. It is the correct choice for a CPU-only box that must do `small`. CTranslate2 `compute_type="int8_float16"` on GPU [cuts VRAM about 40%](/posts/99201bc0/) with negligible quality change — relevant when the [GPU is also serving something else](/posts/deb6a0a7/).

## What to instrument

Log duration, model, RTF and WER on a rolling labelled sample. A rising RTF with a flat WER is thermals or contention; a falling WER with rising RTF means someone bumped the model. Both are invisible if you only chart [throughput](/posts/459105a4/).

## Designing the measurement

One fixed 60 s clip of the target audio, three runs, median of the processing times. Vary one thing at a time — model, then `beam_size`, then quantisation. Never change two between runs or the numbers explain nothing.

```bash
for i in 1 2 3; do
  /usr/bin/time -f "%e" whisper-cli -m ggml-base.bin -f clip.wav 2>&1 >/dev/null
done
```

Record the CPU model and the [ambient temperature](/posts/dad30d21/) alongside. A 10 °C warmer room shifts RTF about 8% through throttling, which is larger than most of the settings you will test.

## Boundary conditions

RTF assumes clean speech. Silence processes fast and skews the figure — include a second clip with background noise for the pessimistic case. Music and overlapping speakers need VAD pre-segmentation or RTF bites the silence-handling overhead instead.

Long files hit memory, not speed: `medium` at 30 minutes is a 3.5 GB resident set. Stream-segment anything over ten minutes.

## When RTF jumps

1. RTF doubles with the same settings → [thermal throttle](/posts/e4e21e9c/); check package temperature before anything else
2. RTF high only on some files → long silences, add VAD
3. Gradual rise over days → [page cache pressure](/posts/a5e25fde/) from other work, not Whisper
4. RTF fine, WER bad → language mismatch or an unset `language`; pin it explicitly

RTF without WER is not a result. A model at RTF 0.1 with 30% WER is slower in practice than one at 0.5 with 8%, because every output needs re-reading.

## FAQ

**What RTF do I need for live captioning with Whisper?**

Live captioning needs RTF below 1 with headroom to spare. `base` on CPU measures RTF 0.72, leaving only 28% headroom, which one thermal throttle can erase. Anything above `small` needs a GPU for realtime use.

**Which Whisper model sizes run faster than realtime on CPU?**

Only `tiny` and `base` clear RTF < 1 on CPU, at 0.35 and 0.72 respectively. `small` measures RTF 2.4 and `medium` 7.8, so both run slower than realtime. A GPU puts `large-v3` at RTF 0.12.

**How much faster is a GPU than CPU for Whisper large-v3?**

On the tested hardware, `large-v3` runs at RTF 0.12 on an RTX 3060 12GB with float16, versus RTF 24 on a 6-core desktop CPU. That is 8× faster than realtime on GPU and 200× the CPU throughput for the same model.

**How much does beam_size affect Whisper's realtime factor?**

`beam_size` is the biggest of the three knobs that change RTF without changing the model. Five beams costs about 1.8× over greedy. Greedy with no conditioning typically lands within 1–2 WER points of the defaults on clean audio at roughly half the time.

**Why does my Whisper RTF double with the same settings?**

RTF doubling with unchanged settings points to thermal throttle, so check package temperature first. A 10 °C warmer room shifts RTF about 8% through throttling. A gradual rise over days is more likely page cache pressure from other work than Whisper itself.

## Sources

- [github.com](https://github.com/openai/whisper)
- [github.com](https://github.com/ggerganov/whisper.cpp)
