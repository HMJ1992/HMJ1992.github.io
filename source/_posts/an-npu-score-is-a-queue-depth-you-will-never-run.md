---
title: "An NPU Score Is a Queue Depth You Will Never Run"
date: 2026-12-09 10:12:17
updated: 2026-12-09 10:12:17
tags:
  - hardware
categories:
  - Hardware
keywords: "npu, memory-bandwidth, inference, an npu score is a queue depth you will never run"
description: "An NPU TOPS figure is batch throughput you will never reproduce, because single stream token generation is limited by memory bandwidth"
cover: /img/covers/54b457dc.webp
abbrlink: 54b457dc
---
*

An NPU's TOPS figure is throughput at a batch size and a duty cycle you will never reproduce in a chat window. Single-stream token generation is limited by [memory bandwidth](/posts/4625b861/), so a chip with four times the NPU throughput can generate tokens at the same speed as the one it replaces.

Tom's Hardware reported this week that an Intel [Core Ultra 9 4950K](/posts/26d784d7/) from the Nova Lake family appeared in Geekbench AI results with an NPU several times faster than Arrow Lake's. The leak is plausible — Arrow Lake shipped a 13 TOPS NPU, Lunar Lake moved to 48, and the industry has been sprinting since. The question worth asking is what a bigger NPU number changes for a workload you actually run.

## What the benchmark is measuring

Geekbench AI reports scores across backends and precisions, and its workloads are batches of small models — image classification, pose estimation, segmentation, a couple of small language models. Throughput is the point. Latency at batch one is not.

| Measurement | What it stresses | Predicts |
|---|---|---|
| Geekbench AI NPU score | sustained INT8 MAC throughput | batch inference on small models |
| Tokens per second, single stream | memory bandwidth | chat responsiveness |
| Time to first token | prefill compute + bandwidth | how long you wait after pressing enter |
| Watts during inference | efficiency at low utilisation | battery life |

A score built from sustained batch throughput says nothing about the second row, and the second row is what people feel.

## The roofline, in one line

Every inference kernel is bounded by either compute or bandwidth. Which one binds is set by arithmetic intensity: operations per byte moved. For a transformer's decode step, you read every weight once to produce one token, so intensity is roughly the parameter count of operations over the bytes of the weights — on the order of one to two operations per byte for a quantised model.

An NPU rated at 48 TOPS paired with 100 GB/s of bandwidth can sustain at most 100 billion bytes per second against a workload demanding one to two operations per byte, which is 100 to 200 GOPS of actual demand. The chip has 48,000 GOPS of peak. It is idle by a factor of several hundred.

```python
def decode_ceiling(bandwidth_gbps, model_params_b, bytes_per_param=1.0):
    # one pass over the weights per token
    weight_bytes = model_params_b * 1e9 * bytes_per_param
    return bandwidth_gbps * 1e9 / weight_bytes

for bw, name in ((89.6, "DDR5-5600, 2 channels"), (273, "LPDDR5X on GB10"), (1000, "8-channel server DDR5")):
    print(f"{name:28s} {decode_ceiling(bw, 8):6.1f} tok/s  (8B at int8)")
```

At 8 billion parameters and int8 weights, a dual-channel desktop tops out near 11 tokens per second, a [273 GB/s unified-memory box](/posts/7f7f1e45/) near 34, and an eight-channel server near 125. Those are ceilings, not measurements; real throughput lands below them because of attention, KV cache traffic and scheduling overhead.

| Platform memory | Bandwidth | Ceiling, 8B int8 | Ceiling, 32B int8 |
|---|---|---|---|
| DDR5-5600 dual channel | 89.6 GB/s | 11.2 tok/s | 2.8 tok/s |
| LPDDR5X unified | 273 GB/s | 34.1 tok/s | 8.5 tok/s |
| 8-channel DDR5 | ~1000 GB/s | 125 tok/s | 31 tok/s |

Notice that none of these numbers contains a TOPS term. That is the whole argument.

## Where a faster NPU does pay

Three workloads genuinely benefit, and they are worth naming because they are not chat.

Small always-on models — wake word, transcription, background blur, OCR on a document scanner — run continuously at low power, and the NPU's efficiency per operation matters more than peak throughput. A 13 TOPS NPU that draws 2 W beats a 50 TOPS one that draws 15 W for a task that has to run all day.

Batch scoring — embedding a corpus, classifying a support queue, running detection over a video archive — is throughput-bound and can saturate the NPU. If your job is 200,000 documents and no human is waiting, the TOPS number is the right number.

Prefill-heavy workloads with long prompts benefit partially. Prefill is compute-bound, so a faster NPU shortens time to first token, but the KV cache traffic grows with context and the bandwidth wall returns as the conversation lengthens.

## The software stack is the gate, not the silicon

A TOPS number on a slide assumes a compiler that can map your graph onto the array. In practice the accelerator is reachable only through specific runtimes, and the ones that exist lag the hardware by quarters.

| Runtime | Uses the NPU | Typical state on launch |
|---|---|---|
| OpenVINO | yes, Intel NPU plugin | first to support new silicon |
| ONNX Runtime | yes, via execution provider | follows OpenVINO |
| llama.cpp | mostly no | CPU/GPU path only |
| PyTorch | partial, via torch.compile backends | experimental |
| Vendor chat app | yes | curated model list only |

The consequence is simple: the model you want to run is probably not on the list of models the NPU stack supports on day one. A 28-core Nova Lake desktop will run any GGUF you throw at it on the CPU at a perfectly respectable speed, and the NPU will sit idle while you wait for a plugin.

```bash
# is there an NPU device at all, and what does the driver call it?
lspci -nn | grep -i -E "neural|npu|vpu"
ls /dev/accel* 2>/dev/null
# OpenVINO device list, if installed
python -c "from openvino import Core; print(Core().available_devices)"
```

If that last line does not list NPU, nothing else in the benchmark matters for you. The check takes ten seconds and saves a purchase.

## Benchmark your own workload, not the chip

The only number that matters is the one your stack produces on your machine. Two commands get you there on a local runtime.

```bash
# tokens per second on a fixed prompt, generation only
ollama run llama3.2:8b --verbose "Summarise the following in one sentence: ..." 2>&1 | grep "eval rate"

# or with llama.cpp, timing split between prompt and generation
./llama-cli -m model.Q8_0.gguf -p "hello" -n 128 --no-display-prompt 2>&1 | grep -E "prompt eval|eval time"
```

Run each three times, take the median, and compare against the bandwidth ceiling above. If you land at 60% of the ceiling, the runtime is doing its job. If you land at 15%, the model is spilling out of fast memory or the backend is not using the accelerator you think it is.

Then change one variable — quantisation, context length, batch size — and measure again. The delta tells you which constraint you are actually against. A model that halves in speed when you double context is bandwidth-bound on the KV cache, and no NPU upgrade fixes that.

## What to do with the leak

Treat the 4950K NPU figure as a signal about Intel's roadmap, not as a reason to wait for a desktop upgrade. If your work is chat with an 8B model, buy bandwidth: fast dual-channel memory, a model that fits in it, and a runtime that keeps it there. If your work is batch inference on a small model, the NPU number is the one to watch, and you should ask for the vendor's own batch-one latency before believing it.

When the chip ships, run the two commands above on a borrowed machine before you buy. The benchmark that decides the purchase is the one you ran, with your model, at your context length, on your battery.

## FAQ

**Why does a higher NPU TOPS score not make chat responses faster?**

Single-stream token generation is limited by memory bandwidth, not compute. A decode step reads every weight once to produce one token, so arithmetic intensity is roughly one to two operations per byte for a quantised model. An NPU rated at 48 TOPS paired with 100 GB/s of bandwidth is idle by a factor of several hundred against that workload.

**How many tokens per second can I expect from an 8B int8 model?**

The article's ceilings are 11.2 tok/s on DDR5-5600 dual channel, 34.1 tok/s on LPDDR5X unified memory, and 125 tok/s on 8-channel DDR5. These are ceilings, not measurements, and real throughput lands below them because of attention, KV cache traffic and scheduling overhead.

**Which workloads actually benefit from a faster NPU?**

Three: small always-on models like wake word, transcription and OCR, where efficiency per operation matters more than peak throughput; batch scoring such as embedding a corpus or classifying a support queue, which is throughput-bound and can saturate the NPU; and prefill-heavy workloads with long prompts, though the bandwidth wall returns as context grows.

**How do I check whether my machine can use the NPU at all?**

Run `lspci -nn | grep -i -E "neural|npu|vpu"` and `ls /dev/accel*` to see whether a device exists. If OpenVINO is installed, `python -c "from openvino import Core; print(Core().available_devices)"` lists available devices. If that last line does not list NPU, nothing else in the benchmark matters for you.

**How do I benchmark my own workload instead of trusting a chip score?**

With Ollama, run `ollama run llama3.2:8b --verbose` on a fixed prompt and grep the "eval rate" line. With llama.cpp, run `./llama-cli -m model.Q8_0.gguf -p "hello" -n 128 --no-display-prompt` and grep "prompt eval" and "eval time". Run each three times, take the median, and compare against the bandwidth ceiling.

## Sources

- [New Geekbench AI 1.0 Benchmark Analysis and Early Results - Signal65](https://signal65.com/research/ai/new-geekbench-ai-1-0-benchmark-analysis-and-early-results/)
- [Tom's Hardware: For The Hardcore PC Enthusiast](https://www.tomshardware.com/)
- [How we test AI PCs: The process of lab testing Copilot+ and other AI PCs | Lapto](https://www.laptopmag.com/laptops/how-we-test-ai-pcs)
