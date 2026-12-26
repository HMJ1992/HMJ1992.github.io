---
title: "Swapping an Embedding Model Rebuilds More Than Your Index"
date: 2026-12-09 09:30:17
updated: 2026-12-09 09:30:17
tags:
  - ai
categories:
  - AI
keywords: "embeddings, vector-index, retrieval, swapping an embedding model rebuilds more than your index"
description: "A new embedding model invalidates every stored vector, similarity threshold and eval baseline, so budget the rebuild before you benchmark recall"
cover: /img/covers/6c90509c.webp
abbrlink: 6c90509c
---
*

A new embedding model is not a drop-in. Every stored vector, every similarity threshold, every [reranker cut](/posts/029dd73b/) and every score in your evaluation set was calibrated against the old model, so the rebuild is the project and the benchmark is the easy part.

Allen AI published SPECTER3 this week on the Hugging Face blog, positioning it for scientific search and patent retrieval. If you run a paper index or a patent corpus, the obvious move is to change one line of config, re-embed a sample, watch recall@10 go up, and ship. That is how you end up with an index where half the documents sit in one vector space and half in another. The symptom is not an error. It is search that gets quietly worse for the queries you never tested.

## What a swap actually touches

An embedding model is not a component you replace. It is a coordinate system, and every number derived from the old system becomes meaningless in the new one.

| Artifact | Tied to the old model | What breaks on swap |
|---|---|---|
| Vector store | all points, same space | mixed spaces, distances meaningless |
| Similarity threshold | score distribution | 0.78 cut admits junk or rejects everything |
| Reranker cutoff | ranking depth | reranker sees different candidate quality |
| Eval set | labelled with old scores | baseline no longer comparable |
| Clustering labels | centroid geometry | topic map reshuffles |
| Dedup rules | near-duplicate radius | duplicates return |

The threshold row is where most teams get burned. Cosine similarity is not on an absolute scale across models. One model puts true paraphrases at 0.82 and unrelated text at 0.61; another puts them at 0.94 and 0.88. Your 0.78 cut, tuned over months, is a number about the old model's geometry. Carry it over and you either return nothing or return everything.

## The storage maths you should run first

Dimension changes are cheap to state and expensive to pay for. Float32 is 4 bytes per component, so a million vectors cost:

```python
def footprint(n, dim, dtype_bytes=4, m=16):
    vectors = n * dim * dtype_bytes
    graph = n * (m * 2 * 4 + 16)   # layer-0 links at M=16, plus level metadata
    return vectors, graph

for dim in (384, 768, 1024, 3072):
    v, g = footprint(1_000_000, dim)
    print(f"{dim:>5}d  vectors {v/1e9:6.2f} GB  graph {g/1e6:5.0f} MB")
```

At [one million documents](/posts/ddeafdab/) that prints 1.54 GB for 384 dimensions, 3.07 GB for 768, 4.10 GB for 1024 and 12.29 GB for 3072. Multiply by ten for ten million documents and the 3072-dimension index lands at 122.88 GB of raw vectors before any graph overhead. The graph is small by comparison, roughly 144 MB per million at M=16, which is why HNSW memory planning is really a vector-width problem.

| Dimensions | 1M vectors | 10M vectors | Re-embed cost index |
|---|---|---|---|
| 384 | 1.68 GB | 16.8 GB | 0.13× baseline |
| 768 | 3.22 GB | 32.2 GB | 0.25× |
| 1024 | 4.24 GB | 42.4 GB | 0.33× |
| 3072 | 12.43 GB | 124.3 GB | 1.00× |

The last column is arithmetic, not measurement: the cost of embedding a corpus scales with the token count, not the width, but the cost of serving it scales with width times count. A 4× wider model quadruples your RAM and roughly quadruples query latency on a CPU index, for a recall gain that may be two points.

## Re-embedding is a batch job with a tail

The naive backfill is a loop over documents calling the model. It works until you hit the long tail: a 90-page patent, a table-heavy PDF, a document that tokenizes to 40,000 tokens and gets truncated at 8,192. Truncation is silent. The document gets a vector representing its first eight thousand tokens, and for a patent that means the claims — the part people search for — are absent.

Measure the tail before you commit:

```bash
# how many documents exceed the model's window?
python - <<'PY'
import json, sys
limit = 8192
over = 0
for line in open("corpus.jsonl"):
    d = json.loads(line)
    if d["tokens"] > limit:
        over += 1
print(f"{over} documents truncated at {limit} tokens")
PY
```

If that number is not near zero, your new model needs chunking, and chunking means the retrieval unit changed. A patent split into 512-token chunks returns a paragraph, not a document, and you now need aggregation logic that did not exist before.

The only honest comparison is a shadow index. Embed a representative sample with the old and new model, keep both, and score the same labelled queries against both.

```python
def compare(queries, labels, old_index, new_index, ks=(1, 10, 50)):
    for k in ks:
        print(k, "old", recall_at_k(old_index, queries, labels, k),
                 "new", recall_at_k(new_index, queries, labels, k))
```

Two rules make the result trustworthy. The eval queries must come from real search logs rather than from the model's own suggestions, because synthetic queries flatter whichever model generated them. And the labels must be judged by a human on a sample of at least a few hundred, since patent relevance is not a cosine threshold.

## Migration order that avoids the incoherent index

Build the new index beside the old one, dual-write new documents to both, backfill history into the new one, and flip reads only when recall on the shadow index beats the baseline on the same query set. Keep the old index for two weeks after the flip. If the new model is wrong for your corpus, the rollback is a config change rather than a re-embed of everything.

Budget the job by tokens, not documents. A million patents at an average of 6,000 tokens is six billion tokens; at a realistic 20 million tokens per hour on a single GPU that is 300 GPU-hours, and the number you actually plan capacity against. Run the first ten thousand documents, measure your own throughput, then multiply. Do not take a vendor's throughput figure for a corpus whose length distribution you have not plotted.

Keep the eval set frozen and versioned alongside the index. When SPECTER4 arrives, the comparison you want is against today's numbers in today's space, and that only exists if you wrote it down.

## Dense-only recall hides behind your keyword layer

Many scientific search stacks are hybrid: BM25 plus vectors, fused with reciprocal rank fusion. If yours is, a weaker embedding model can look adequate because the lexical half carries exact terminology — gene names, CAS numbers, claim phrases. That masking disappears the moment you evaluate on paraphrased queries, which is precisely what users type when they do not know the terminology.

```python
def rrf(rank_lists, k=60):
    scores = {}
    for ranks in rank_lists:
        for pos, doc in enumerate(ranks, 1):
            scores[doc] = scores.get(doc, 0) + 1.0 / (k + pos)
    return sorted(scores, key=scores.get, reverse=True)
```

Run the ablation before the swap: dense only, lexical only, fused. If dense-only recall is far below fused, your embedding model has been a passenger, and upgrading it will not move the number you care about. If dense-only is close to fused, the swap is worth the rebuild.

## Quantisation buys the memory back

If the new model is wider than the old one and RAM is the constraint, store vectors as int8 or binary rather than float32. Int8 is a 4× reduction with a small recall cost that is usually recoverable by rescoring the top few hundred candidates with float32. Binary is 32× and needs a full-precision rescore pass to be usable.

| Storage | Bytes per 1024-d vector | 10M vectors | Needs rescore |
|---|---|---|---|
| float32 | 4,096 | 40.96 GB | no |
| int8 | 1,024 | 10.24 GB | recommended |
| binary | 128 | 1.28 GB | required |

Quantisation does not fix a mixed-space index. It only makes a correct one affordable. Do the rebuild first, then compress.

Write the rebuild as a script in the repo, not a notebook. The second time you swap models you will want the same steps, and the third time the person running it will not be you.

## FAQ

**How much RAM does a 3072-dimension vector index need for 10 million documents?**

At 10 million documents, 3072-dimension float32 vectors require 122.88 GB of raw vector storage, plus roughly 1.44 GB of graph overhead at M=16. The article's table rounds this to 124.3 GB total. Serving cost scales with width times count, so a 4× wider model roughly quadruples RAM and CPU query latency.

**Why does my similarity threshold stop working after swapping embedding models?**

Cosine similarity is not on an absolute scale across models. One model might place true paraphrases at 0.82 and unrelated text at 0.61, while another puts them at 0.94 and 0.88. A threshold like 0.78 tuned on the old model's geometry will either admit junk or reject everything in the new space.

**How do I know if my documents will be truncated by the new model's token limit?**

Run a script over your corpus counting documents whose token count exceeds the model's window, such as 8,192 tokens. If that number is not near zero, the new model needs chunking, which changes the retrieval unit. A truncated 90-page patent loses its claims, the part people actually search for.

**What is a shadow index and why do I need one before flipping?**

A shadow index embeds a representative sample with both old and new models, keeping both live so you can score the same labelled queries against each. It is the only honest comparison. Flip reads only when recall on the shadow index beats the baseline on the same query set.

**Does quantization fix a mixed-space index after a model swap?**

No. Quantization only makes a correct index affordable by reducing storage, such as int8 at 4× reduction or binary at 32×. It does not repair an index where half the documents sit in one vector space and half in another. Do the rebuild first, then compress.

## Sources

- [GitHub - allenai/SPECTER2 · GitHub](https://github.com/allenai/specter2)
- [allenai (Ai2)](https://huggingface.co/allenai)
