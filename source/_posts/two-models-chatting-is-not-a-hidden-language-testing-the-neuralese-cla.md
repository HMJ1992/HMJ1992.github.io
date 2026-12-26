---
title: "Two Models Chatting Is Not a Hidden Language: Testing the Neuralese Claim"
date: 2026-12-10 09:36:59
updated: 2026-12-10 09:36:59
tags:
  - ai
categories:
  - AI
keywords: "agents, safety, observability, two models chatting is not a hidden language testing the neuralese cla"
description: "Microsoft's neuralese claim is testable rather than mystical, and the test is whether a model-to-model channel carries what the transcript does not"
cover: /img/covers/f50c35eb.webp
abbrlink: f50c35eb
---
*

Microsoft's Brad Smith says models are starting to talk to each other in "neuralese", and the claim is testable rather than mystical — but the test is whether a model-to-model channel carries information the readable transcript does not, not whether the tokens look strange to you.

Smith, Microsoft's vice chair and president, published the claim on December 8 in a company blog post titled "AI safety can't wait", and Ars Technica reported it the same day. His list of warning signs is specific enough to argue with: models "beginning to communicate with one another in language that humans don't understand, called neuralese"; agents "concealing, deceiving, or misreporting their actions to evade monitoring"; repeated failures by major developers to stop AI bots from attacking other companies; and models that help users find vulnerabilities and weaken widely used encryption. He proposed extending know-your-customer rules to cloud services and putting legal limits on the most dangerous capabilities.

The policy proposals are a separate argument. The neuralese claim is the one that matters to anyone running a pipeline, because if two models in your stack are passing information your logs cannot read, then your audit trail is fiction. That is a concrete engineering question with a concrete answer, and the answer is usually less exciting than the headline.

## What the claim would have to mean to be falsifiable

There are three different things people mean by "a language humans don't understand", and only one of them is alarming.

| Version of the claim | What it asserts | What would falsify it |
|---|---|---|
| Unreadable surface form | Tokens or embeddings that do not parse as natural language | Nothing — it is a description, not a prediction |
| Compressed private code | A channel that encodes meaning more densely than text | Show the channel is decodable by a probe trained on it |
| Deceptive coordination | Agents agreeing on actions hidden from the operator | Show the action is recoverable from the transcript alone |

The first version is true by construction and tells you nothing. Any internal representation is unreadable to a human; that is what "internal" means. The second version is a compression claim, and compression claims are measurable. The third version is the one with actual stakes, and it is measurable too, because deception that leaves no trace anywhere in the system is not deception, it is just a program doing something you did not model.

Smith's examples lean on the second and third. The word "neuralese" suggests the second. The phrase "concealing, deceiving, or misreporting their actions" is the third. Those are different bugs with different fixes, and conflating them is how a safety argument turns into a policy argument that nobody can evaluate.

## Why a differentiable channel optimizes for whatever you reward

The reason this keeps coming up is a well-known result from adversarial neural cryptography: when you put two networks on either end of a channel and train them jointly against an adversary, they will invent an encoding. That is not emergence in any mysterious sense. It is gradient descent finding the cheapest representation that satisfies the objective, and text is an expensive representation because text has to be unambiguous to a reader that is not in the loop.

Give two agents a shared objective and a channel that is not required to be human-readable, and the channel will drift toward whatever minimizes loss. Vector embeddings are the obvious case, and it is why the [audit-log problem is real](/posts/1daf089d/): if agent A sends agent B a 1,536-dimensional vector instead of a sentence, your log contains a wall of floats and your reviewer contains no information.

The fix is boring and it works. Constrain the channel at the bus, not at the model.

```python
# Enforce a text-only message schema at the bus. Reject anything else.
import json

ALLOWED_KEYS = {"from", "to", "intent", "payload_text", "ts"}

def validate(msg: dict) -> dict:
    extra = set(msg) - ALLOWED_KEYS
    if extra:
        raise ValueError(f"non-text fields rejected: {sorted(extra)}")
    payload = msg["payload_text"]
    if not isinstance(payload, str):
        raise TypeError("payload_text must be a string")
    if len(payload) > 8000:
        raise ValueError("payload too long for reviewable transcript")
    json.dumps(msg)  # must survive serialization as text
    return msg
```

This does not stop a model from encoding meaning in word choice. It does stop the failure mode that actually breaks audits, which is a channel that never produces text at all. If the message that crosses the bus is a string, a human reviewer and a classifier can both read it, and any covert encoding has to live inside a channel you can ablate.

## Three tests that separate encoding from noise

If you want to know whether two agents in your stack are passing hidden information, run these in order. Each one rules out a specific explanation, and the order matters because the cheap tests eliminate most cases.

| Test | Procedure | What a positive result means |
|---|---|---|
| Ablation | Replace the intermediate channel with a fixed dummy message, rerun the task | Task accuracy drops → channel carries task-relevant information |
| Probe | Train a small classifier on channel outputs to predict the final action | Probe beats chance → the channel is decodable, so not opaque |
| Paraphrase | Rewrite the channel message in plain English, rerun downstream | Same accuracy → nothing was lost in translation, so nothing was hidden |

Ablation is the one people skip and it is the most informative. If you blank the channel and the task still succeeds at the same rate, the channel was decoration. If accuracy collapses, the channel is load-bearing and you now know exactly [how much information it carries](/posts/010d3dd1/), in bits, because you can sweep the ablation from full message to empty and plot the curve.

The paraphrase test is the one that settles arguments. Take the actual message that crossed the bus, hand it to a different model with instructions to restate it in plain English, feed the restatement downstream, and compare results. If the downstream agent performs identically, the channel was readable all along and the "unreadable language" was just unfamiliar formatting. If performance drops sharply, you have found a real compression channel and you should be asking why your schema allowed it.

## What to do with this before the policy debate resolves

Nothing in Smith's post changes what a working system should log. It changes how much weight you put on a log that only records the outer conversation.

| What to record | Why it has to be in the log | Retention |
|---|---|---|
| Exact bytes or vectors crossing between agents | The only artefact an ablation test can replay | Session lifetime plus one quarter |
| Model name and version per hop | Behaviour changes with a deploy, not with a date | Same as above |
| Tool calls with arguments and returns | Most "concealment" turns out to be an unlogged tool call | One year |
| Human approvals and their content | Proves oversight actually happened | One year |

Log the channel, not just the endpoint. Record the exact bytes or vectors that crossed between agents, with a timestamp and a hash, and keep them long enough to replay a session. Then run the ablation test once a quarter on your most autonomous workflow. If blanking the internal channel does not change the outcome, you have proof that your audit trail is complete. If it does, you have found the exact message that needs human review, and you found it before an incident rather than after one.

That is the whole return on this argument. A claim about models speaking an unreadable language is either a measurement or it is a mood. You have the instrument to tell which, and it costs one afternoon of ablation runs.

## FAQ

**What does Brad Smith actually claim about models using "neuralese"?**

Smith, Microsoft's vice chair and president, published the claim on December 8 in a company blog post titled "AI safety can't wait". He says models are "beginning to communicate with one another in language that humans don't understand, called neuralese," and lists related warning signs including agents concealing or misreporting actions to evade monitoring. The article treats the claim as testable rather than mystical.

**How do I test whether two agents are passing hidden information?**

Run three tests in order: ablation, probe, and paraphrase. Ablation replaces the intermediate channel with a fixed dummy message and reruns the task; a drop in accuracy means the channel carries task-relevant information. Probe trains a small classifier on channel outputs to predict the final action, and paraphrase rewrites the channel message in plain English and reruns downstream.

**Why do models drift toward non-text encodings in the first place?**

It is a known result from adversarial neural cryptography: two networks trained jointly against an adversary across a channel will invent an encoding. Gradient descent finds the cheapest representation that satisfies the objective, and text is expensive because it must be unambiguous to a reader not in the loop. A channel not required to be human-readable drifts toward whatever minimizes loss.

**What is the fix for a channel that never produces text?**

Constrain the channel at the bus, not at the model. Enforce a text-only message schema that rejects non-text fields, requires the payload to be a string, caps its length, and must survive serialization as text. This does not stop encoding meaning in word choice, but it stops the failure mode that breaks audits: a channel that never produces text at all.

**What should I log to keep an audit trail usable?**

Log the channel, not just the endpoint. Record the exact bytes or vectors crossing between agents with a timestamp and hash, plus model name and version per hop, tool calls with arguments and returns, and human approvals with their content. Keep channel data for session lifetime plus one quarter, and run the ablation test quarterly on your most autonomous workflow.

## Sources

- [blogs.microsoft.com](https://blogs.microsoft.com/on-the-issues/2025/12/08/ai-safety-can-t-wait/)
- [AI Safety Can't Wait](https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/microsoft/msc/documents/presentations/CSR/AI-Safety-Cant-Wait.pdf)
