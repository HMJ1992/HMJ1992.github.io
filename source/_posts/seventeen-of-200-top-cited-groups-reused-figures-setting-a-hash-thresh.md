---
title: "Seventeen of 200 Top-Cited Groups Reused Figures: Setting a Hash Threshold That Survives Rescaling"
date: 2026-12-13 09:37:08
updated: 2026-12-13 09:37:08
tags:
  - ai
categories:
  - AI
keywords: "image-hashing, research, forensics, seventeen of 200 top cited groups reused figures setting a hash thresh"
description: "Perceptual hashing finds rescaled duplicates at a threshold you can defend with a control set, and misses cropped panels however you tune it"
cover: /img/covers/0bbdb278.webp
abbrlink: "0bbdb278"
---
*

Perceptual hashing finds rescaled and recompressed duplicates at a threshold you can defend with a control set. It does not find a cropped figure that was relabelled, and on western blots it will call two different experiments identical.

Casey Handmer published an audit on 10 December that points a [science error-discovery pipeline](/posts/dc7052ae/) at Alzheimer's research and reports obvious image recycling in 17 of the 200 most-cited groups in the field. By his account it cost under $100 of tokens and a few days on one desktop GPU. His framing is careful and worth copying: the claim is that specific panels in specific papers contain [the same pixel data](/posts/e082785a/) as panels in other papers described as different experiments, specimens or patients. Not that anyone intended to deceive.

That distinction is not pedantry. It is the difference between a tool that finds something and a tool that accuses someone, and it lives entirely in the threshold you pick and the control set you calibrate against.

## Four hashes, four failure modes

Perceptual hashing is a family, not a function. Each variant throws away different information, and the information it throws away is exactly the transform it stops noticing.

| Hash | What it keeps | Survives | Fails on |
|---|---|---|---|
| aHash | Average brightness per 8x8 cell | Global rescale, mild JPEG | Any brightness or gamma shift, crops |
| dHash | Horizontal gradient signs | Rescale, gamma change, mild noise | Vertical-only edits, mirroring |
| pHash | Low-frequency DCT coefficients | Rescale, JPEG, slight blur, minor crop | Strong crop, rotation, panel relabelling |
| wHash | DCT weighted by a wavelet map | Rescale, JPEG, contrast | The same crops as pHash, at more cost |

For figure-reuse work, pHash is the default and dHash is the cheap first pass. A dHash at distance 0 to 2 will surface the obvious cases in a few hundred milliseconds per thousand images, and the obvious cases are most of what a first scan finds. Run pHash on the survivors.

None of them survive a crop. That is the structural limit and it is worth stating plainly, because a cropped panel pasted into a new figure with a new label defeats every one of these hashes at the same time. Handmer's write-up is explicit that some of the matches are near-identical pixels, not near-identical hashes, which is a stronger claim and requires pixel comparison after the hash narrows the field.

## Calibrating a threshold instead of picking one

The number people quote for pHash is "distance under 10 is a match". That number is wrong in both directions depending on your corpus, and the only way to fix it is a control set of images you know are unrelated.

```python
import imagehash, itertools
from PIL import Image

def dist(a, b, kind="phash", size=8):
    h = {"phash": imagehash.phash, "dhash": imagehash.dhash,
         "ahash": imagehash.average_hash}[kind]
    return h(Image.open(a), hash_size=size) - h(Image.open(b), hash_size=size)

control = [f"control/{i}.png" for i in range(50)]   # 50 figures you know are distinct
scores = sorted(dist(a, b) for a, b in itertools.combinations(control, 2))
print("control min/median/max:", scores[0], scores[len(scores)//2], scores[-1])
# set your threshold just below the control minimum, never at a round number
```

The control minimum is your false-positive floor. If two figures you know are independent land at distance 6, then a threshold of 8 will produce matches that are not matches, and every one of them costs you credibility when you publish a list. Take the control minimum, subtract two, and report the number you used.

A control set of 50 is enough to find the floor and not enough to prove a false-positive rate. If you intend to publish counts, go to 500 and report the rate you measured. Anything less is an anecdote with a decimal point.

## Where the method breaks in a way that matters

Three failure modes will produce a wrong answer even with a good threshold.

Crop plus relabel is the first. A panel lifted from one figure, cropped to its central region, brightness-matched and pasted into a new composite has no hash relationship to its source at any distance that does not also flood you with false positives. Catching it needs local feature matching, which is a different tool with a different false-positive profile, and the honest description of that pipeline is "slower and noisier".

Deliberate normalisation is the second. If someone adjusts levels, applies an unsharp mask and rotates two degrees, pHash degrades gracefully and the distance creeps up. The match does not disappear, it moves into the band where your threshold decides the answer, which is the worst place for it to be.

Blots are the third and the most expensive. Western blots and gel images are bands on a gradient, and two independent blots of the same protein at the same exposure look alike to a perceptual hash. This is where a naive scan generates the accusations that end up retracted, and where a control set drawn from the same journal and the same year is not optional.

Rotation and mirroring deserve their own line because they are cheap to apply and completely defeat the standard variants. A 90-degree rotation changes every row and column ordering, and a horizontal flip inverts every gradient sign, so dHash and aHash see a different image. pHash is more forgiving on small rotations and still fails on a flip. If you want those cases, hash the image in four rotations and both mirrorings and take the minimum distance across the eight, which multiplies your compute by eight and your recall on that class from near zero to near one.

## The pipeline that produces a defensible list

Order matters more than the hash. Four passes, each cheaper than the next, each one narrowing what the next has to look at.

```bash
# pass 1: metadata, free. same authors, same year, same journal
# pass 2: dHash at distance <= 2 over all pairs, ~1 ms per pair
# pass 3: pHash at distance <= control_min - 2 on pass-2 survivors
# pass 4: pixel diff on aligned pairs, report SSIM and the bounding box
python3 scan.py --in figures/ --out candidates.jsonl \
  --dhash-max 2 --phash-max "$(python3 -c 'print(int(input())-2)' <<< "$CONTROL_MIN")" \
  --report ssim,bbox,source_path
```

Pass 4 is what makes a finding publishable. A hash distance is an argument; two panels at structural similarity 0.98 with the same dust speck in the same corner is evidence. Record the bounding box and the SSIM value for every pair you report, so that someone else can check your work against the journal's own files instead of trusting your threshold.

## What the numbers from that audit imply for your own scan

Seventeen of 200 top-cited groups, under $100 of tokens, a few days on one GPU. Handmer also notes that by the published rates of error discovery, correction and retraction, roughly 90% of research errors stay undiscovered. Those two figures together are the argument: the scan is cheap relative to the corpus, and the corpus is barely examined.

The cost comparison he draws is the one to keep. The NIH spends on the order of $124 per second on Alzheimer's research by his arithmetic, so the entire audit cost less than one second of that budget. Whatever you think of the specific findings, the marginal cost of running a hash scan over any literature you already have PDFs for is close to zero.

Start with the control set. Fifty figures from ten papers you know are unrelated, hashed and scored pairwise, gives you the floor. Then run dHash over everything, and only then decide whether the survivors are worth the pixel comparison. Do not start with the accusation; start with the threshold, because the threshold is the part that survives review.

## FAQ

**Why did the audit use perceptual hashing instead of plain file comparison?**

Perceptual hashing finds rescaled and recompressed duplicates that a plain file comparison would miss. The hash keeps only coarse image information, so a figure that has been rescaled or saved at a different JPEG quality still lands at a small distance from its source. A byte-level comparison fails on any of those transforms.

**Which perceptual hash should I use for figure-reuse screening?**

Use pHash as the default and dHash as a cheap first pass. A dHash at distance 0 to 2 surfaces the obvious cases in a few hundred milliseconds per thousand images, and the obvious cases are most of what a first scan finds. Run pHash on the survivors.

**How do I set the pHash threshold for my own corpus?**

Build a control set of images you know are unrelated and score them pairwise. The control minimum is your false-positive floor; take it, subtract two, and report the number you used. Never pick a round number like 10, because that number is wrong in both directions depending on your corpus.

**Can perceptual hashing detect a cropped figure that was relabelled?**

No. None of the hash variants survive a crop, so a panel cropped to its central region, brightness-matched and pasted into a new composite has no hash relationship to its source. Catching that needs local feature matching, which is a different tool with a different false-positive profile.

**Why do western blots produce false positives in a hash scan?**

Western blots and gel images are bands on a gradient, and two independent blots of the same protein at the same exposure look alike to a perceptual hash. That is where a naive scan generates accusations that end up retracted. A control set drawn from the same journal and year is not optional for blot work.

## Sources

- [github.com](https://github.com/JohannesBuchner/imagehash)
- [pypi.org](https://pypi.org/project/ImageHash/)
