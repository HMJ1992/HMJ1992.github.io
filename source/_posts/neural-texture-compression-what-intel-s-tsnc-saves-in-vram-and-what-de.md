---
title: "Neural Texture Compression: What Intel's TSNC Saves in VRAM and What Decode Costs"
date: 2026-12-12 10:23:40
updated: 2026-12-12 10:23:40
tags:
  - gpu
categories:
  - Hardware
keywords: "textures, gpu, compression, neural texture compression what intel s tsnc saves in vram and what de"
description: "Intel's TSNC claims 18x smaller texture memory, about 1.8 bits per texel against BC7's 8, but a shader-decoded texture loses the filtering that came free"
cover: /img/covers/64bf2b64.webp
abbrlink: "64bf2b64"
---
*

Intel's TSNC claims up to 18× smaller memory footprint than uncompressed textures, which works out to roughly 1.8 bits per texel against BC7's 8. That is a real bandwidth win and a real filtering problem: a texture decoded in a shader cannot use the hardware's free bilinear filtering and mip selection.

Phoronix reported this week that Intel published Texture Set Neural Compression as open source, under an MIT licence, aimed at the storage, streaming, [VRAM and bandwidth cost](/posts/b36e6437/) of physically based rendering materials. The SDK ships compression and decompression APIs, an HLSL API, command-line tools for encode, decode and dump, and a GUI editor. Build scripts currently target Windows 11 and Direct3D 12, with Arc B series as the focus and most functionality working on A series and on AMD and NVIDIA hardware.

## The claim, converted into bits per texel

Eighteen times smaller than uncompressed is a number you can place on the same axis as the block formats everyone already uses, and that comparison is more informative than the multiplier.

| Format | Bytes per texel | 4K texture | Ratio to 32-bit RGBA | Hardware filtering |
|---|---|---|---|---|
| 32-bit RGBA, uncompressed | 4.0 | 67 MB | 1:1 | Yes |
| BC7 / ASTC 4×4 | 1.0 | 16.8 MB | 4:1 | Yes |
| ASTC 6×6 | 0.44 | 7.4 MB | 9:1 | Yes |
| TSNC at the claimed 18× | ~0.22 | ~3.7 MB | 18:1 | No, shader decode |

The derived row is arithmetic on Intel's own multiplier, not a measurement: 4 bytes per texel divided by 18 is 0.22 bytes, or about 1.8 bits. That is roughly four and a half times better than BC7 and about twice as good as the most aggressive ASTC block size a GPU will filter in hardware.

Add mipmaps and the totals grow by a third, which matters because the base level is the number in the slide and the mip chain is the number in your memory budget.

```python
# Size of a texture set at each format, with a full mip chain.
def size_mb(w, h, bytes_per_texel, mips=True):
    base = w * h * bytes_per_texel
    total = base * (4 / 3) if mips else base
    return total / (1024 ** 2)

for name, bpt in [("RGBA32", 4.0), ("BC7", 1.0), ("ASTC 6x6", 0.44), ("TSNC 18x", 4.0/18)]:
    print(f"{name:>10}: {size_mb(4096, 4096, bpt):6.1f} MB  (4K, mips)")

# A PBR material set is several textures, not one.
per_set = 5   # albedo, normal, roughness, metallic, AO
print("set total, BC7:", round(size_mb(4096, 4096, 1.0) * per_set, 1), "MB")
print("set total, TSNC:", round(size_mb(4096, 4096, 4.0/18) * per_set, 1), "MB")
```

The set arithmetic is why neural compression is being aimed at materials rather than at single textures. Five 4K maps in BC7 cost about 112 MB; the same set at the claimed ratio costs about 25 MB. On a [12 GB card streaming a scene](/posts/a1e4f04c/), that difference is the difference between two texture sets resident and five.

## The cost that the ratio does not show

Block-compressed formats are decoded in the texture units, and the texture units also do the filtering: bilinear taps, anisotropic samples and mip selection all happen on data that stays compressed until the moment of sampling. A neural codec breaks that arrangement. The data has to be decoded before it can be filtered, and decoding happens in a shader.

That changes three things at once. Filtering becomes arithmetic you write rather than a sampler state you set, so a trilinear tap that was free becomes several decode-and-blend operations. Mip selection has to be decode-aware, or you decode a full-resolution block to sample a distant surface. And the decode cost scales with the number of texture fetches per pixel, which for a PBR material is five or more.

The saving is bandwidth, and bandwidth is the binding constraint on modern GPUs far more often than ALU is. That is the bet: spend shader cycles to move fewer bytes. Whether it wins depends on how much of the frame is texture-bound, which is exactly the sort of thing a vendor demo picks to favour.

## What "open source" and "Windows 11" mean together

An MIT licence on the SDK is the useful part, because it lets an engine vendor integrate the decoder without a negotiation. The build scripts targeting Windows 11 and Direct3D 12 are the limit: this is a reference implementation for one API on one platform, and a Vulkan or Metal path is work someone else has to do.

The editor application matters more than it sounds, because texture compression is a visual judgement before it is a numerical one. Being able to encode a set, look at the result at 400% on the surfaces where it fails, and adjust is what separates a codec people adopt from one they benchmark once. Every block format that survived did so with good tooling around it.

For anyone running Linux, that means the encoder and decoder tools are usable now for offline work — compressing your own texture sets and measuring the result — while the real-time path waits for a Vulkan implementation. Measuring offline is worth doing: encode a set, decode it, compare against BC7 at the same bitrate, and look at the normal maps first, because normal maps are where neural codecs traditionally smear the high-frequency detail that lighting depends on.

## Why the unit is a texture set, not a texture

The name is the technical claim. Neural codecs win on material sets because the channels are correlated: albedo, roughness and ambient occlusion describe the same surface at the same resolution, and a network that sees all of them can spend bits where the set disagrees rather than coding each map independently.

A single albedo map has no such structure to exploit, which is why block formats tuned per texture plateau around four to one for colour data and why 18× on one map alone would be implausible. On a five-map set with a shared decoder, the correlations are real and the ratio is credible in the same way that video codecs beat image codecs: the extra dimension is what pays.

That has a practical consequence for adoption. You cannot drop TSNC into a pipeline that streams textures individually as the camera approaches; the encoder needs the whole set, which means the asset pipeline has to produce sets rather than loose maps. Engines that already treat a material as a unit get this for free, and engines that do not will find the integration is a content problem before it is a rendering problem.

## What to test before believing the multiplier

Take one material set from a project you know. Encode it with the TSNC tools, decode it, and measure three things: peak signal-to-noise on the albedo, angular error on the normals, and the shader cost of a decode-then-filter path against the sampler version. The first two decide whether it looks right; the third decides whether the bandwidth you saved survives contact with the frame budget.

Intel's claim is about footprint, and footprint is the easy half. The hard half is that the hardware filtering you gave up was free, and the replacement is not.

## FAQ

**How much VRAM does TSNC save compared with BC7?**

Intel's TSNC claims up to 18× smaller footprint than uncompressed textures, working out to roughly 1.8 bits per texel against BC7's 8. In practice, a five-map 4K PBR material set that costs about 112 MB in BC7 costs about 25 MB at the claimed ratio.

**Why can't TSNC textures use hardware filtering?**

Block-compressed formats are decoded in the texture units, which also perform bilinear taps, anisotropic samples and mip selection on data that stays compressed until sampling. A neural codec breaks that: the data must be decoded in a shader before it can be filtered, so filtering becomes arithmetic you write rather than a sampler state you set.

**What platforms does the TSNC SDK currently support?**

The build scripts target Windows 11 and Direct3D 12, with Arc B series as the focus and most functionality working on A series and on AMD and NVIDIA hardware. On Linux, the encoder and decoder tools are usable now for offline work, while the real-time path waits for a Vulkan implementation.

**Why is the compression ratio measured per texture set rather than per texture?**

Neural codecs win on material sets because the channels are correlated: albedo, roughness and ambient occlusion describe the same surface, so a network seeing all of them can spend bits where the set disagrees. A single albedo map has no such structure, which is why block formats plateau around four to one for colour data.

**What should I measure before trusting the 18× figure?**

Encode one material set from a known project with the TSNC tools, decode it, and measure peak signal-to-noise on the albedo, angular error on the normals, and the shader cost of a decode-then-filter path against the sampler version. The first two decide whether it looks right; the third decides whether the saved bandwidth survives the frame budget.

## Sources

- [Texture Set Neural Compression Sample · GitHub](https://github.com/GameTechDev/TextureSetNeuralCompressionSample)
- [tsnc - Intel(R) Texture Set Neural Compression SDK](https://github.com/intel/tsnc)
