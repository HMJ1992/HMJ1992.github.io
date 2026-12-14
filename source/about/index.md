---
title: About Bytecraft
date: 2026-12-03 09:00:00
updated: 2026-12-14 09:00:00
type: about
comments: false
description: What Bytecraft is, where the information comes from, and how to tell verified facts from inference.
keywords: about bytecraft, technical blog editorial policy, sources
---

Bytecraft is a technical notebook about running infrastructure: local AI models,
VPS operations, self-hosting, and the Linux, macOS and Windows details that
official documentation tends to skip.

## Where the information comes from

Every post is written from primary sources — vendor documentation, project
repositories, RFCs, release notes and standards. Each post ends with a
**Sources** section listing the pages actually used, so you can check any claim
against the original.

Commands, flags and configuration keys come from that documentation or from the
project's source code. Where a post describes a sequence of steps, the steps are
the ones the documentation specifies, in the order it specifies them.

## What is verified and what is not

Some posts describe behaviour the author has reproduced on a real machine. Where
that is the case, the post says so in the text.

Where a post reasons from documentation rather than from a reproduction — for
example, estimating what a configuration change will cost, or projecting how a
protocol will behave under conditions the docs do not cover — the text says the
figure is derived. Numbers that come from a published specification are quoted
with the source.

If a claim is neither reproduced nor sourced, it does not belong in a post. If
you find one that slipped through, that is a bug and I want to hear about it.

## What this site covers

- AI tooling that runs outside a browser tab — local models, agents, and the
  plumbing between them and your data
- VPS and hosting operations: provisioning, Nginx, Docker, Cloudflare, cost control
- Self-hosting and home labs: storage, backups, monitoring, power and noise
- Web3 infrastructure from an operator's angle: running nodes, key handling
- Linux, macOS and Windows behaviour that the manuals leave out

## What this site does not do

No piracy, no credential sharing, no "get around a service's limits" content.
No guides that only work because someone else is paying for the bandwidth.
If a tutorial depends on violating a provider's terms, it does not belong here.

## Editorial independence

This site is supported by display advertising. Advertising never determines what
gets covered, and no vendor has editorial input. Where a link is an affiliate
link it is disclosed at the point of the link.

## Corrections

A wrong command in a guide is a bug, and a wrong number is worse. If something
here does not match what you see on your own machine, send the details through
the [contact page](/contact/) — including the version you are running and the
error you got. Corrections are applied to the post and noted in its update date.
