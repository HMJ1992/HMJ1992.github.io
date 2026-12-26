---
title: "Intel's PISA Landed in LLVM: What a Portable GPU ISA Changes in Your Build"
date: 2026-12-08 09:28:10
updated: 2026-12-08 09:28:10
tags:
  - gpu
categories:
  - AI
keywords: "compilers, gpu, llvm, intel s pisa landed in llvm what a portable gpu isa changes in your bu"
description: "Intel's PISA back end is landing in LLVM 24.1, which gives Intel GPUs a documented portable ISA layer and changes what your build pipeline should target"
cover: /img/covers/edc3d0ef.webp
abbrlink: edc3d0ef
---
*

Intel's PISA back end began landing in LLVM this week and ships in LLVM 24.1 around the end of February, which gives Intel GPUs a documented portable ISA layer for the first time. That changes your build pipeline more than it changes your kernel code.

Phoronix reported on 7 December that the initial PISA enablement has gone into mainline LLVM: target registration and a back-end stub, the IR intrinsics, the register file and instruction set with an MC layer, GlobalISel lowering, an instruction selector, the code generation pipeline with its lowering passes, and an assembly printer. That is a complete emission path rather than a sketch of one. The work is aimed at LLVM 24.1, due around the end of February, and the specification is published on GitHub rather than handed out under NDA.

The interesting part is not that Intel has another instruction set. It is that PTX is the reason CUDA code survives a GPU generation, and PTX is a proprietary format owned by the vendor that compiles it. Every other route to portable GPU code either targets a different execution model or hands the last mile back to a closed compiler. PISA is Intel trying to arrange the same deal on its own silicon, with the spec public and the back end in an upstream compiler.

## Three layers that get confused

A portable ISA sits between your source and the machine code, and what it promises depends on which layer you are looking at.

| Layer | Owner | Documented | Survives a GPU generation | Ships as |
|---|---|---|---|---|
| PTX | NVIDIA | Yes, as a target format | Yes, JIT-compiled by the driver | Text IR in the binary |
| SPIR-V | Khronos | Yes, open spec | Yes, within the Vulkan/OpenCL model | Binary module |
| PISA | Intel | Yes, on GitHub | Stated design goal | LLVM back end, 24.1 |
| SASS / Gen ISA | NVIDIA / Intel | No | No | Vendor-compiled binary |

The last row is the one that traps people. SASS is what actually runs, it is undocumented, and a fat binary full of SASS is a bet that the driver will keep accepting that exact encoding. PTX exists so you do not have to make that bet. PISA exists so Intel customers do not have to make it either.

## What "portable" means here

PISA is described as portable across GPU models and families, which is a narrower claim than portable across vendors. Nothing in the LLVM landing suggests a kernel compiled to PISA will run on an AMD or NVIDIA part. The promise is that one binary can target several generations of Intel GPU with [close-to-metal performance](/posts/9f1ef007/), instead of being recompiled per SKU or falling back to a slower generic path.

For a homelab or a small shop with a [mixed fleet of Intel GPUs](/posts/347ebab6/), that is worth something concrete: one build artifact, fewer per-machine toolchains, and the ability to add a new card without a rebuild. For a shop with one GPU model, it buys almost nothing today.

There is a second, quieter benefit. A documented ISA can be disassembled and inspected. When a kernel runs 30 percent slower than the roofline says it should, being able to read the emitted instructions is the difference between a hypothesis and a guess.

## Check what your toolchain emits

Most teams do not know which IR their GPU code actually contains. Five commands settle it, and they run on the build machine rather than the target.

```bash
# 1. Which GPU targets does this clang know about?
clang --print-targets | grep -iE 'spir|nvptx|pisa|intel'

# 2. What is inside the object you already ship?
llvm-objdump -h kernel.o | grep -iE 'nvptx|spirv|pisa'
cuobjdump -lelf ./app 2>/dev/null | head

# 3. If SPIR-V, look at the actual module
spirv-dis kernel.spv | head -40

# 4. Runtime view: which devices and drivers are live
sycl-ls
clinfo -l 2>/dev/null | head

# 5. Record it, so the next person does not re-derive it
clang --version >> build/toolchain.txt
```

If step 2 shows only SASS, you are shipping vendor-compiled binaries and every driver update is a recompile you did not schedule. If it shows PTX, you have forward compatibility but you are locked to one vendor. A SPIR-V module is the most portable of the three and the least predictable in performance, because the driver's final compilation step is where the optimisations you did not write happen.

## The part that is still missing

A back end that emits code is not a compute stack. The runtime, the math libraries, the profiling tools and the performance models all have to exist before PISA is something you deploy against, and the LLVM landing covers only the compiler half. Intel's Compute Runtime for Windows and Linux is where the rest is being built, and that is the piece to watch over the next two quarters.

Practical caution: the PISA pull requests landing now include a back-end stub and a code generation pipeline, which is exactly the stage where a compiler produces correct-looking assembly that is wrong in the corners. Do not put PISA output in front of users this quarter. Put it in a side toolchain, compile a known-good kernel, and diff the assembly against what you get today.

## Why the back end is the boring part

A target in LLVM is not a compiler pass, it is a contract. Register file, calling convention, instruction selection patterns, a disassembler, and an assembler that agrees with the disassembler. Getting that wrong is how you end up with an ISA that exists on paper and nowhere else, which is roughly what happened to several vendor IRs in the 2010s.

The seven pull requests Phoronix listed cover the whole contract: target registration, intrinsics, the MC layer, GlobalISel lowering, the instruction selector, the codegen pipeline, and the assembly printer. That sequence is the order in which a target becomes usable, and seeing it land in one week suggests the work was done in a branch and split for review rather than built in public.

What is not in those pull requests is a cost model. LLVM needs to know how expensive each instruction is before it can schedule anything sensibly, and a target without a cost model produces code that is correct and slow. If your first PISA kernel runs at half the expected throughput, that is the first place to look, not the hardware.

## What to do with this before February

Pin your compiler. LLVM 24.1 will arrive in distributions at different times, and a GPU toolchain that silently changes between builds is a debugging session you will not enjoy. Keep the system compiler for the system and put the GPU toolchain in its own prefix.

Then write down the answer to one question per kernel: does this need to survive a hardware generation, or does it need to be fast on the card in the rack today? The first answer points at IR that a future compiler can retarget. The second points at vendor binaries and a rebuild schedule.

Run the five commands above on your build machine now, paste the output into the repository, and note which kernels would break if you had to change GPU vendor next quarter. That list is the actual cost of the lock-in, and it is smaller than most people assume until they count it.

## FAQ

**When does Intel's PISA back end ship in LLVM?**

PISA began landing in mainline LLVM in early December and is aimed at LLVM 24.1, which is due around the end of February. The initial enablement covers target registration, IR intrinsics, the register file and instruction set with an MC layer, GlobalISel lowering, an instruction selector, the code generation pipeline, and an assembly printer.

**Does PISA mean one binary will run on AMD or NVIDIA GPUs?**

No. PISA is described as portable across Intel GPU models and families, which is a narrower claim than portable across vendors. Nothing in the LLVM landing suggests a kernel compiled to PISA will run on an AMD or NVIDIA part. The promise is that one binary targets several generations of Intel GPU instead of being recompiled per SKU.

**How can I tell what IR my GPU binaries actually contain?**

Run five commands on the build machine. Check which GPU targets your clang knows with `clang --print-targets`, then inspect an existing object with `llvm-objdump -h` or `cuobjdump -lelf`. For SPIR-V, disassemble with `spirv-dis`. If you see only SASS, you are shipping vendor-compiled binaries and every driver update is an unscheduled recompile.

**Why would a new PISA kernel run slower than expected?**

A back end without a cost model produces code that is correct and slow, because LLVM needs to know how expensive each instruction is before it can schedule sensibly. The cost model is not in the pull requests that landed. If your first PISA kernel runs at half the expected throughput, that is the first place to look, not the hardware.

**Should I deploy PISA output in production this quarter?**

No. The pull requests landing now include a back-end stub and a code generation pipeline, the stage where a compiler produces correct-looking assembly that is wrong in the corners. Put PISA in a side toolchain, compile a known-good kernel, and diff the assembly against what you get today. The runtime, math libraries and profiling tools are still being built in Intel's Compute Runtime.

## Sources

- [Introduction — Portable ISA (PISA) Specification v0.1](https://intel.github.io/pisa/)
- [Intel proposes upstreaming PISA GPU backend to LLVM](https://freenode.net/article/intel-proposes-upstreaming-pisa-gpu-backend-to-llvm)
