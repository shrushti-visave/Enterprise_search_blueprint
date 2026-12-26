# Data Card

## Current Evaluation Data

`data/evaluation/milestone3_golden.json` is a synthetic fixture with four fictional documents and four hand-labeled questions. It is designed to smoke-test ranking and citation wiring, not represent a production corpus. It contains no personal data and has no external licensing dependency.

## Intended Future Corpus

The project blueprint proposes public technical documentation, official policy/standards, SEC EDGAR filings, CUAD contracts and clearly labeled synthetic internal documents. Before ingestion, record source URL, retrieval date, version, license/terms review and any preprocessing. Respect source rate limits and data-use terms.

## Labels and Split

The current fixture has no train/dev/test split because it is too small. The eventual 100-150 query set should include exact identifier, paraphrase, multi-hop, date/version, unanswerable and permission-denied queries, with chunk-level evidence labels and fixed train/dev/test assignment.

## Known Gaps

No 300-1,000-page corpus, scanned-document OCR evaluation, annotator agreement or dataset licensing report has been completed yet.
