# LedgerRelay

**Do three agents need three copies of a filing?** An extractor, an analyst and a reviewer check whether a fictional company's FY26 operating margin reaches 10%. Meko hands the next process two recoverable, cited records. The review screen shows where even an apparently correct verdict can hide a unit error.

[Interactive replay](https://prstnpang-dotcom.github.io/ledgerrelay-contextcon/) · [Video](https://prstnpang-dotcom.github.io/ledgerrelay-contextcon/walkthrough.mp4) · [Slides](LedgerRelay.pdf)

## Try it in under a minute

Open index.html from the downloaded folder in any modern browser. Choose **Show a unit error**. In Ember 16 the analyst returned a fraction for a percentage. Check lines 11 and 2, then change operating profit from 173 to 169. The claim flips. At 170 it meets the threshold exactly. Reset restores the trace. The calculator is local and deterministic. The trace is a replay of actual model and Meko CLI calls, not fresh inference in the browser.

## Results on a second set of 18 synthetic filings

Each row includes 54 model calls. All three paths saw the same inputs, including prior-year and adjusted figures. All six possible run orders were used at each length.

| Handoff | Tokens | Per filing | Median s | Mean s | Verdicts | Raw quality | Direct API spend |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full filing | 30,381 | 1,687.8 | 2.13 | 3.07 | 18/18 | 100% | $0 |
| Compact direct | 15,701 | 872.3 | 2.00 | 1.99 | 18/18 | 97.78% | $0 |
| Meko memory | 15,701 | 872.3 | 2.50 | 2.48 | 18/18 | 97.78% | $0 |

Sending fewer lines cut measured LLM tokens by **48.32%** versus forwarding the entire report. The direct compact control tied Meko. Meko added an auditable handoff across processes and recovered 36/36 saved records after a service restart. Its median latency was higher. The first full run took 15.50 s, so mean latency is a poor basis for a speed claim. Timings include local CLI and model calls. Token totals use llama.cpp prompt plus completion counters with caching disabled. They exclude embedding work, electricity and hardware.

| Lines per filing | Filings | Full | Compact | Meko |
|---|---:|---:|---:|---:|
| 12 | 6 | 5,353 | 3,607 | 3,607 |
| 24 | 6 | 8,928 | 4,832 | 4,832 |
| 48 | 6 | 16,100 | 7,262 | 7,262 |

Raw quality is the mean of five checks per filing. Revenue, operating profit, both citations, margin within 0.01 percentage points and the final verdict each contribute one fifth. On filings 16 and 18, both shorter paths returned a ratio in a percentage field. The new guard verifies the quoted lines against the filing, recomputes the percentage with decimal arithmetic and flags inconsistent units. This was added after the experiment. The original scores remain unchanged. Cases are generated templates with exact arithmetic reference values. These results do not measure reliability on real financial statements, large-scale memory ranking or investment performance.

## Verify the records

From the repository root with Python 3.12, no service, model, keys or nonstandard libraries are needed for this replay. Keep assertions enabled. File hashes cover the released bytes.

~~~sh
python -B confirm.py
python -B -m unittest -v
python -B audit.py
python -B dashboard.py
python -B release_view.py
~~~

The first command checks the 54 workflows, 162 distinct model requests and recovery receipts. The test suite includes mutations to a quoted amount, the citation, a search result and numerical output. The final commands rebuild the earlier ten-case development summary, its dashboard and the interactive replay. Keep the first and revised development runs separate from the 18 new reports. See [protocol](protocol.md), [revision](revision.md), [scaling design](fresh.md) and [run summaries](evidence/scale18/summary.json).

## Reproduce inference locally

Only for a fresh experiment. Supply your own permitted Gemma 4 E4B IT Q4_K_M GGUF and llama.cpp Vulkan build 13548 matching the fingerprints in evidence/model.json. Run a dedicated server bound to loopback. On Windows use llama-server.exe.

~~~sh
llama-server -m gemma-4-E4B-it-Q4_K_M.gguf --alias ledger --host 127.0.0.1 --port 18947 -c 4096 -np 1 -ngl 99 --no-webui --reasoning off
~~~

Install the official [Meko local CLI](https://github.com/yugabyte/meko/releases/tag/meko-v1.20261215.0) in an isolated Linux environment, with meko and meko-cli on PATH. First start may download assets. The included Windows adapter expects a dedicated WSL distribution LedgerMeko, user ledger, with the official binaries in /home/ledger/meko-1.20261215.0/bin. Run the Meko service commands there. Do not use a shared instance.

~~~sh
meko start --port 17777
meko status
~~~

Confirm the context engine is ready and Cloud is not linked. In the project root run the following against a new folder.

~~~sh
python -B demo.py 3 meko
python -B fresh.py evidence/reproduction --run
~~~

Restart only that Meko service, then run the following to retrieve all 36 records by search and verify their IDs and contents.

~~~sh
python -B confirm.py evidence/reproduction --recover
~~~

The released logs pseudonymize local request IDs, datapack IDs and record IDs consistently. They are for offline checks only. Recovery needs the new experiment's unmodified local files. Each Meko workflow uses a distinct datapack and separate CLI processes to add and search the cited lines, then the calculation. It checks returned IDs and evidence with at most two memories per pack. Stop your own Meko instance and llama-server after use. Data persists in the local Meko installation.

## Authorship and scope

Solo ContextCon entry, Challenge 8. AI assistance was substantial and included code generation, experiments, testing, documentation and presentation production. The original ten verdict labels involved human adjudication. The new 18 cases use programmatic references. No external audit or third-party endorsement is implied. Only fictional records appear here. No model weights or third-party binaries are distributed. Default copyright terms apply. No open-source license is granted.
