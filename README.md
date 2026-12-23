# AI-Powered Control Validation Agent

A quarterly access review can show that every submitted record was approved and still miss an account. This Python assistant starts with the account population, reconciles it against review decisions and removal tickets, and gives a second-line reviewer a list of exceptions to investigate.

**Scope** · Local portfolio prototype for one control. The included financial services example is fictional. All checks run without an API key. An optional local language model selects supporting excerpts from case notes.

## Run the example

Use Python 3.11 or later. The project uses only the standard library.

```bash
git clone https://github.com/JustinRLew/ai-control-validation.git
cd ai-control-validation
python agent.py assess demo.json
```

Open **review.html** in a browser for a printable brief. **review.json** contains the findings, source references and a SHA-256 digest of the input file. Use `python3` instead of `python` if needed.

### What the reviewer sees

Two of five accounts have supporting records for all account checks. The other three require follow-up.

| Account | Finding | Evidence to check |
| --- | --- | --- |
| A102 | Removal took seven days against a five-day limit | Compare the March 15 decision with ticket IAM-42 on March 22. |
| A103 | The account holder reviewed their own access | Check the reviewer ID and request an independent review. |
| A104 | The account appears in the population without a review | Request the dated review or document the coverage gap. |
| A101, A105 | The supplied records meet the account checks | Confirm the records are authentic and the population is complete. |

A missing record leaves a question open. It does not establish that someone failed to perform the control.

## How the assessment works

1. **Check the policy.** Look for an owner, quarterly cadence, authorized reviewers and a removal deadline. Report missing or invalid fields separately from account findings.
2. **Reconcile the population.** Match accounts to decisions and tickets by exact ID. Reject ambiguous inputs such as duplicate decisions, unknown accounts and future evidence.
3. **Test operation.** Check the review quarter, reviewer independence, authority and calendar days to removal. An open removal within the deadline is pending. Once overdue, the absence of a ticket is flagged as missing evidence.
4. **Find context.** When enabled, the model sees candidate notes containing the account ID and selects a relevant excerpt. The program checks the source index, literal text and account ID before displaying it. A match establishes provenance only. Reviewers still evaluate relevance and truth.
5. **Record a decision.** A person accepts the assessment, returns it for follow-up or escalates it. The model cannot sign off or change rule outcomes.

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

Run `python -m unittest -v`. Tests cover the deadline boundary, unauthorized and self-reviews, input conflicts, missing evidence, fabricated quotes, HTML escaping and history separation. The integration test uses a simulated chat service and skips if port 11434 is occupied. It checks the adapter and review flow. Real model accuracy remains unmeasured.

The prototype assumes a trustworthy population and a single decision per account. It cannot verify source authenticity, identify omitted accounts outside the supplied list or determine overall control effectiveness. Reviewer IDs are self-reported. Local files and SQLite history can be edited. Production use would require authenticated reviewers, protected evidence storage, retention controls and independent validation of the rules and model.
