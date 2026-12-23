# AI-Powered Control Validation Agent

**Five accounts were in scope. Only four appeared in the review file.** If an analyst started with completed reviews, they would miss the fifth account entirely.

I built this Python prototype to help an independent risk reviewer check quarterly access reviews. It compares the account list with review decisions and removal tickets, shows which records support each finding, and leaves the final decision with the reviewer.

[**Open live demo**](https://justinrlew.github.io/ai-control-validation/) · [Architecture](docs/architecture.md) · [36-second walkthrough (MP4)](docs/walkthrough.mp4) · [Inspect the synthetic case](demo.json) · [Run it locally](#run-the-example)

*To watch, open the MP4 and select **Download raw file** on GitHub.*

[![Quarterly access review showing two of five accounts supported, a late removal and a self-review](docs/overview.png)](docs/walkthrough.mp4)

*The report above comes from a fictional finance team. The demo runs offline with model assistance disabled.*

## Try the live dashboard

[Open Control desk](https://justinrlew.github.io/ai-control-validation/) in a modern browser. No installation, sign-in or model key is needed.

1. Select **A102** and expand **Inspect source records**. Compare the decision date with the ticket date. Search for **manager** to find a possible explanation for the delay.
2. Filter to **Missing**. The note for **A104** mentions a transfer. It does not establish that a review happened.
3. To try document retrieval, save the sentence below as a TXT file or text-based PDF. Select **Add evidence**, then search for **roster** under A104. The source points back to the passage. The finding stays open.
4. Choose **Record decision**, enter a sample reviewer ID and explain what evidence you would request. Download the history if you want to keep it. Reloading clears the tab.

> A104 appears on the March 19 transfer roster. The receiving manager has not supplied a dated review.

**Use fictional data only.** The demo processes evidence in browser memory. A history download includes imported text. The public deployment has no user accounts, shared case storage or model endpoint. The offline CLI provides separate SQLite history.

## What a reviewer would do

The policy names an owner, sets a quarterly schedule, lists authorized reviewers and gives the team five calendar days to remove access. All four fields are present. That still leaves three questions about how the control operated.

| Account | Evidence | Follow-up |
| --- | --- | --- |
| **A102** | The March 15 removal decision set a March 20 deadline. Ticket IAM-42 closed March 22. | Check for account activity during the two extra days and investigate the delay. |
| **A103** | The account and reviewer IDs match. | Request a fresh review from an authorized, independent reviewer. |
| **A104** | The account appears in the population but has no matching decision. | Ask for the dated record. Missing evidence alone cannot establish whether the review occurred. |

A101 and A105 met the account checks. In this example, reviewer R22 returns the assessment for follow-up. The application records the reason against a fingerprint of the exact report, so a later revision has its own decision history.

![Review history showing R22’s decision and follow-up requests for the three accounts](docs/decision.png)

## Engineering decisions

**Use rules for facts and a model for context.** The five-day deadline is a date calculation. Anyone can reproduce the A102 result from `/reviews/1`, `/removals/0` and `/policy/removal_days` in [demo.json](demo.json). The model has no role in that calculation.

**Limit what the model can contribute.** An optional local model can select an excerpt about why a delay occurred. For A102, the notes mention a wait for manager approval. The agent accepts an excerpt only if the account ID and exact text appear in the cited note. The reviewer checks whether that explanation is credible. A quote cannot clear a finding.

**Keep the review usable during an outage.** The rule engine and report work without a model. If the local service is unavailable, the report identifies the incomplete step. The integration test uses a simulated chat service. Live model accuracy remains unmeasured.

## Run the example

Use Python 3.11 or later. The project uses only the standard library.

```bash
git clone https://github.com/JustinRLew/ai-control-validation.git
cd ai-control-validation
python agent.py assess demo.json
```

Open **review.html** in a browser for a printable brief. **review.json** contains the findings, source references and a SHA-256 digest of the input file. Use `python3` instead of `python` if needed.

### Optional local AI

With Ollama running locally and a local model installed, substitute your model tag for the example below.

```bash
python agent.py assess demo.json --model llama3.2 --out assisted.json
```

The adapter posts to the loopback chat endpoint on port 11434 with proxies and redirects disabled. Use a locally hosted model and verify your runtime settings before sharing any notes. Stick to synthetic data. If the service is unreachable, the report identifies the incomplete model step and keeps the rule results. Unverified excerpts are discarded. Treat even exact quotes as untrusted content.

### Record the human review

```bash
python agent.py decide review.json return --reviewer R22 --reason "Request independent review for A103 and coverage evidence for A104. Investigate IAM-42."
```

Available decisions are `accept`, `return` and `escalate`. Acceptance records agreement with the assessment, including any exceptions. Each decision appends a UTC timestamp, reviewer ID and reason to **history.sqlite**, keyed to the exact JSON report digest. The command refreshes the HTML with the matching history. A new assessment overwrites its output paths, so choose a distinct `--out` for each case you want to keep.

## From documents to follow-up questions

The dashboard uses PDF.js to extract text and an embedded Orama vector database to rank passages. Each passage has a 512-dimensional word-hash vector. This is lexical retrieval. It can miss synonyms and does not require a hosted embedding service. The exact account ID must appear in the passage.

Use text-based PDFs (up to 30 pages) or UTF-8 TXT files, up to 5 MB each and 600 indexed passages in total. Image-only scans require OCR first.

**Export case** downloads the structured case plus the default top matches for unresolved account findings. Search terms affect the display only. The export is a retrieval subset, so keep your source files. Place the downloaded file beside the Python scripts to try the offline assessment.

```bash
python agent.py assess retrieved-case.json --out retrieved-review.json
```

With a locally installed Ollama model, the optional retrieval-augmented generation (RAG) step can draft follow-up questions. Replace the model tag below with your local tag.

```bash
python draft.py retrieved-case.json --model llama3.2 > questions.json
```

Each proposed question must come with a matching account ID and an exact excerpt from a retrieved passage. The code checks the source and quote, then labels the question as an unverified draft. The question itself still needs human review. The model cannot change policy results, record a decision or contact a control owner. Live model quality has not been evaluated.

### Run the dashboard locally

The Python CLI remains dependency-free. For the browser dashboard, use Node.js 24 with npm and Python 3.11 or later in a clean checkout.

```bash
npm install --no-save --ignore-scripts --package-lock=false @orama/orama@3.1.18 pdfjs-dist@6.5.438 esbuild@0.28.2
python build_site.py
python -m http.server 8000 --bind 127.0.0.1 --directory _site
```

Open [localhost](http://127.0.0.1:8000/). To review another synthetic population, run `python build_site.py --case my-case.json` and serve `local-site` instead. Move the previous build folder before rebuilding. Both folders contain the full case. Never publish a custom case folder.

[Architecture diagrams and trade-offs](docs/architecture.md) · [Dashboard build and deployment](.github/workflows/pages.yml) · [Browser smoke test](web/check.py)

## Input contract

Copy [demo.json](demo.json) to try another synthetic case. Use ISO dates (YYYY-MM-DD) and a completed calendar quarter. References such as `/reviews/1` point to the second entry in the original JSON array.

| Field | Expected value |
| --- | --- |
| case, quarter, as_of | Display name, YYYY-Q1 through YYYY-Q4, and evidence cutoff after quarter end |
| policy | Object with owner, cadence, reviewers and removal_days (integer from 0 to 365) |
| accounts | Nonempty list of unique IDs in the same identity namespace as reviewers |
| reviews | At most one record per account with account, by, date and decision (retain or remove) |
| removals | At most one closure per remove decision with account, date and ticket ID |
| notes | Optional list of plain text strings mentioning exact account IDs |

## Verification and limits

Run `python -m unittest -v`. Tests cover the deadline boundary, unauthorized and self-reviews, input conflicts, missing evidence, fabricated quotes, HTML escaping and history separation. The integration test skips if port 11434 is occupied.

The prototype assumes a trustworthy population and a single decision per account. It cannot verify source authenticity, identify omitted accounts outside the supplied list or determine overall control effectiveness. Reviewer IDs are self-reported. Local files and SQLite history can be edited. Production use would require authenticated reviewers, protected evidence storage, retention controls and independent validation of the rules and model.

## Code guide

- [Dashboard](web/desk.js) handles passage retrieval and reviewer interaction. [The builder](build_site.py) reuses the original assessment engine.
- [Draft generator](draft.py) produces optional follow-up questions with [offline contract tests](test_draft.py).
- [agent.py](agent.py) validates input, applies policy rules, verifies suggested excerpts and records decisions.
- [report.py](report.py) renders a printable HTML brief and escapes untrusted text.
- [Unit tests](test_agent.py) and the [end-to-end test](test_integration.py) exercise the rules and review workflow.
- [Demo capture](docs/demo.py) generates the screenshots and captioned video from the synthetic example. See the [demo workflow](.github/workflows/demo.yml) for setup.
