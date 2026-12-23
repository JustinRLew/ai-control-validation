# Architecture and engineering decisions

A reviewer needs to distinguish a missed deadline from missing evidence. Those cases require different follow-up even when a language model is unavailable. The Python assessment is the single source of rule outcomes for both interfaces.

## Data flow

```mermaid
flowchart TD
  A["Account population and policy"] --> C["Python control checks"]
  B["Decisions and removal tickets"] --> C
  C --> D["Report and input digest"]
  D --> E["CLI report"]
  D --> F["Browser review queue"]
  E --> G["SQLite decision history"]
  F --> H["Session decisions and JSON download"]
  F --> I["Account and finding query"]
  J["Case notes and local PDF or TXT"] --> K["Page extraction and chunking"]
  K --> L["In-memory Orama index"]
  I --> L
  L --> M["Ranked excerpts with sources"]
  M --> N["Reviewer inspection"]
  M --> O["Export retrieved case"]
  O --> P["Optional local model"]
  P --> Q["Check quote and account"]
  Q --> N
```

## Follow a finding through the system

1. The input lists A102, reviewer R18, a March 15 removal decision, a five-day deadline and a March 22 ticket. The assessment reports seven elapsed calendar days. It cannot infer whether anyone used the account during the gap.
2. The dashboard shows the finding beside its source records. Adding a document can change the supporting excerpts. It cannot rewrite a date or remove a finding.
3. A search for **manager** retrieves a note about delayed approval. The reviewer can verify that statement against the referenced ticket. A matching phrase alone does not establish the cause.
4. The reviewer may export the default retrieval results, generate candidate questions locally, and record a decision. A decision always applies to the entire assessment.

## Why these choices

| Decision | Benefit | Cost or limit |
| --- | --- | --- |
| Evaluate structured records in Python at build time | The website and CLI apply the same rules. The public site needs no write API. | A new account population requires a new build. |
| Use an embedded Orama vector database | Text extraction and ranking work in the browser without a hosted embedding service. | The index disappears on reload. It is designed for small case files. |
| Hash words into 512 dimensions and rank by cosine similarity | Cheap, repeatable lexical matching with no model download. | Hash collisions and synonyms can affect ranking. Scores are not calibrated confidence estimates. |
| Check exact account IDs and require literal quotes | Reduces cross-account matches and rejects fabricated quotes. | A true quote can still be irrelevant or misleading. |
| Keep generated questions separate | A reviewer can reject a suggestion without changing the finding. | No automated resolution or evidence authentication. |

## Retrieval contract

PDF.js reads the text layer one page at a time. TXT uses the browser's UTF-8 decoder. Passages contain up to 75 words with 15 words of overlap. Pointers identify the note or document, PDF page and passage. PDF whitespace is normalized, so quote verification applies to the extracted passage. Scans need OCR before import.

The query combines an account ID with the finding and action, or a reviewer search. Search results require the exact account ID and at least one typed term when a search contains words. A document that mentions multiple accounts still needs manual inspection. The UI displays at most three passages per query. Export collects the union of the default top three results for each open account finding. Typing a search changes the displayed evidence only.

The optional local drafting command sends at most three matching passages per finding to the loopback model adapter. It checks source membership, quote length, literal containment, account ID and question format. The check does not establish that a generated question follows logically from the quote. Invalid replies cause abstention. An unavailable service leaves the deterministic assessment usable.

## Deployment and trust boundaries

```mermaid
flowchart TD
  A["Main branch"] --> B["Build synthetic case"]
  B --> C["Chromium smoke test"]
  C --> D["Publish site artifact"]
  D --> E["GitHub Pages"]
  E --> F["Browser session"]
  G["Local evidence"] --> F
  F --> H["User downloads"]
  H --> I["Optional local CLI"]
```

- Only the generated synthetic site directory goes to Pages. The deployment job has Pages and identity-token permissions. The build job has read access. Browser code and the PDF worker are served with the app.
- The public site serves the complete fictional input. A custom build embeds its entire input in a readable JSON file. Keep local builds off public hosting. Use synthetic data only.
- Browser decisions are temporary, and a history download contains added passages. The CLI stores local decisions in SQLite by report digest. These histories do not automatically synchronize. Neither system authenticates the reviewer or provides tamper-proof storage.
- Treat all excerpts as untrusted. The browser renders text, the report escapes markup and the model has no action tools. Review model output manually. Do not treat a local model tag as proof that the runtime operates offline.
- For organizational use, add authenticated access, a controlled evidence repository, retention and deletion policies, independent source reconciliation, protected audit logs, operational monitoring and approved model validation before using real records.

## Verification

Run `python -m unittest -v` for rule, rendering, history and stubbed adapter checks. The dashboard workflow builds a fresh synthetic site and exercises a generated PDF, TXT evidence, similar account IDs, exports, safe text rendering and narrow-screen layout in Chromium. Neither test suite requires a live model.
