# ADR 0005: Evidence-grounded answers with structural citation validation

## Status

Accepted for Milestone 5.

## Decision

Use an OpenAI-compatible chat-completions adapter behind an async provider protocol. The prompt treats retrieved text as untrusted data and requests JSON with answer, abstention and chunk-ID citations. Validate every citation against the retrieved set; abstain when evidence is missing or citations are invalid.

## Limitations

Structural validation proves that cited chunks were retrieved, not that every generated claim is semantically supported. A larger citation-support evaluation and provider-specific tests remain necessary. The provider key is environment-injected and never returned in API errors.
