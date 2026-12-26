---
title: "PDF Text Layers Against Portable Markdown: What Page Extraction Costs in Tokens"
date: 2026-12-12 09:41:40
updated: 2026-12-12 09:41:40
tags:
  - ai
categories:
  - AI
keywords: "rag, pdf, tokens, pdf text layers against portable markdown what page extraction costs i"
description: "A Portable Markdown file carries its text, layout and assets in one place, removing the extraction step that quietly pads every retrieval pipeline"
cover: /img/covers/80b84253.webp
abbrlink: "80b84253"
---
*

A PDF is a print format with a text layer bolted on; a Portable Markdown file is text with its layout attached. For anything feeding a model, the second one removes an extraction step that [costs tokens, reordering](/posts/5a2dad84/), and silent failure on scanned pages. The format is young — its viewer needs WebAssembly — so use it where you control the source, not where you receive documents from strangers.

Portable Markdown surfaced on Hacker News this week with a single claim worth testing: one file that reads as text and prints as pages. A `.pmd` file is Markdown plus a small CSS subset, with fonts and images embedded as base64 or as text sections, and a layout model specified in whole numbers so that the same file breaks into the same lines and pages on every machine. It can also emit a tagged PDF with outline, links, form fields and notes.

For a [retrieval pipeline](/posts/ddeafdab/) the interesting sentence is the boring one: "a program reads it with no extraction step and no OCR."

## What extraction actually costs

Take a 20-page report, 500 words a page, two columns. Extraction from the text layer is not free and it is not deterministic across tools. The common failure modes are known: column interleaving, running headers and footers repeated on every page, hyphenated line breaks, ligatures, and tables flattened into one token stream per cell in reading order that no longer matches the visual grid.

| Format | Extraction step | Typical overhead | Reproducible layout |
|---|---|---|---|
| PDF, born-digital | Text layer parse, order repair | Headers, footers, page numbers repeated per page | No, renderer-dependent |
| PDF, scanned | OCR | OCR errors, no table structure | No |
| HTML | Boilerplate strip | Navigation, cookie banners, footers | No |
| Portable Markdown | Read the text section | Style and asset sections, which you skip | Yes, by specification |

The overhead column is the one that bites. A footer of twelve words on twenty pages is 240 words of noise that appears nowhere in the source document but [lands in your context window](/posts/010d3dd1/), and it lands between the sentences you care about, which is worse than at the end.

## Measuring it on your own corpus instead of trusting a table

Do not take the overhead estimate above as a measurement. Measure your own files. The point of the exercise is that the number varies by an order of magnitude between a vendor whitepaper and a scanned government form.

```bash
# per-page token proxy: words * 1.33 is a rough English token estimate
for f in docs/*.pdf; do
  pages=$(pdfinfo "$f" | awk '/^Pages:/{print $2}')
  words=$(pdftotext -layout "$f" - | wc -w)
  echo "$f pages=$pages words=$words per_page=$((words / (pages>0?pages:1)))"
done
```

Anything above about 600 words per page on a document you know to be sparse is extraction noise, not content. Compare against the same document read as plain text and the delta is your boilerplate tax. This is arithmetic on your files, not a benchmark of the format.

## Where the text-over-picture design pays off

The reference viewer draws each page as an image and lays the text over it, so the text is selectable and searchable while nothing in the document executes. That is a security property as much as a rendering one: a document that cannot run script cannot exfiltrate the machine that opens it, which is not true of the PDF readers most people have installed.

For pipelines the property that matters is different. Because layout is specified down to the rounding of each division in whole numbers, a `.pmd` file can record where every word sits and anyone can re-lay it out and compare byte for byte. That makes "the renderer ate my table" a testable claim rather than an argument.

## What it does not solve

Signatures are reserved space with no specification yet, so anything needing a legally recognised signature stays on PDF. The build tooling targets Windows 11 and Direct3D 12 today, which tells you the reference implementation is a demo, not a production renderer. And a format nobody else has heard of is a format your counterparties will send you as a PDF anyway.

The realistic split is asymmetric: consume PDFs, produce `.pmd` for documents you generate and control — internal reports, invoices, anything that goes into your own retrieval index. Generation is where you win, because you own the structure at the moment of writing and do not have to recover it later.

## The migration test that costs an hour

Pick ten documents you have already extracted and re-extracted badly. Convert the three that are yours to produce, keep them as `.pmd`, and index both versions. Then ask the same five questions against each index and count how often the answer differs. If the `.pmd` side wins on table questions and ties everywhere else, you have learned something real about your pipeline's weakest step.

Keep the PDFs. The format's whole argument is that text and layout travel together; the corollary is that you should not be the only copy of a document in a format with one implementation.

## The part that matters for chunking

Retrieval quality is decided before the model sees anything, at the chunk boundary. A PDF gives you pages, and pages are the wrong unit: a table spanning a page break becomes two fragments that each look like garbage, and a sentence hyphenated across the break loses a word in the middle. Layout-aware extraction tools recover most of this, and each of them costs either money or a dependency you now have to keep patched.

A format where the text section is the document removes the guesswork. Chunk on the Markdown structure — headings, list items, table rows — and the fragments correspond to something a human wrote on purpose. That is not a small gain in a retrieval system, because every downstream step inherits the boundary you chose.

## The check that decides it in ten minutes

Extraction quality is measurable without a model in the loop. Take one page with a table and one page with a two-column layout, run your extractor, and compare the output against the page as a human reads it. Three things go wrong in a predictable order: the columns interleave, the table becomes a list of cell fragments, and the footnote lands mid-sentence.

Score each on a four-point scale and you have a per-tool number that predicts downstream retrieval quality better than any vendor benchmark, because it is measured on your documents. The pattern to watch for is a tool that scores well on prose and badly on tables, which is most of them, and tables are where the questions people actually ask tend to live.

Portable Markdown's answer to this is structural rather than statistical: the table is a table in the text section, and the layout model places it. You are not recovering a grid from positional heuristics, you are reading one. That is the argument to test, and the ten-minute version of the test is a single page with a merged header row.

## What to ask a vendor who sends you one

If a supplier offers you a `.pmd`, ask three questions. Does the file carry its fonts and images, or does it reference paths that will break on your machine. Is the layout expressed in whole numbers, so that two renderers agree, or is it a hint that each renderer interprets differently. And can it emit a tagged PDF, because the accessibility review will happen whether or not you planned for it.

A no on any of those means you have received a document with a proprietary renderer dependency, which is a worse position than a PDF. The format is only worth adopting where you control both ends.

## FAQ

**What is Portable Markdown and how does it differ from PDF?**

Portable Markdown is a format that reads as text and prints as pages: Markdown plus a small CSS subset, with fonts and images embedded and a layout model specified in whole numbers so the same file breaks into the same lines and pages on every machine. A PDF is a print format with a text layer bolted on, so feeding a model requires an extraction step that Portable Markdown removes.

**Why does extracting text from a PDF cost tokens?**

Extraction from a PDF text layer is not free and not deterministic across tools. Column interleaving, running headers and footers repeated on every page, hyphenated line breaks, ligatures, and tables flattened into one token stream all add overhead. A footer of twelve words on twenty pages is 240 words of noise that lands between the sentences you care about.

**How do I measure extraction overhead on my own documents?**

Run a per-page token proxy on your files: count pages with pdfinfo, extract words with pdftotext, and divide. Anything above about 600 words per page on a document you know to be sparse is extraction noise, not content. Compare against the same document read as plain text and the delta is your boilerplate tax.

**Why are page boundaries bad for chunking?**

Retrieval quality is decided at the chunk boundary before the model sees anything, and pages are the wrong unit. A table spanning a page break becomes two fragments that each look like garbage, and a sentence hyphenated across the break loses a word in the middle. With Portable Markdown you chunk on Markdown structure — headings, list items, table rows — so fragments match what a human wrote on purpose.

**Can I replace all my PDFs with Portable Markdown?**

No. Signatures are reserved space with no specification yet, so anything needing a legally recognised signature stays on PDF. The build tooling targets Windows 11 and Direct3D 12 today, and a format nobody else has heard of is a format your counterparties will send you as a PDF anyway. Consume PDFs; produce Portable Markdown for documents you generate and control.

## Sources

- [portable-markdown/spec: The specification ...](https://github.com/portable-markdown/spec)
- [Portable Markdown (PMD) – Markdown with a fixed page layout](https://portablemarkdown.com/)
- [Portable Markdown – A PDF Alternative](https://news.ycombinator.com/item?id=50859578)
