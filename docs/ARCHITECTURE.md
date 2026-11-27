# Architecture

The existing Next.js application serves React pages and TypeScript Route Handlers.
Better Auth validates database sessions. SQL access predicates enforce document
ownership before vector/keyword retrieval and before returning citations or files.
Drizzle manages schema changes; PostgreSQL persists documents, vectors, private
file bytes, sessions, telemetry and feedback. Python scripts evaluate and verify
these paths; they are not an application backend.

## Local path

The preserved Ollama runtime supplies qwen3.8 answers and EmbeddingGemma768 query
and document vectors. Hybrid search combines vector and keyword ranks using RRF.
The shared answer pipeline streams through observability and citation validation.
Invalid answers cannot enter the existing optional public cache; private/history
responses bypass it. Reranking and public caching default OFF.

## Hosted workspace

`DOCRAG_DEPLOYMENT=recruiter-demo` selects the stricter profile. Provider/model and
database configuration are validated. The profile requires explicit Gemini,
a reviewed model, server-only key, verified billing acknowledgement, a dedicated
versioned database and separate 1,536-dimensional Gemini vectors. The database
metadata must match before retrieval. Cloud code never redirects to local Ollama
or a paid model as a fallback.

With `DOCRAG_WORKSPACE_ENABLED=true`, guests can ask free-form questions about the
public corpus after reviewing the processing conditions. Signed-in users can
upload eligible PDFs and ask questions across their selected documents. The
server checks the account's processing permission, enforces quotas, and derives
private document access from the authenticated session. Each citation refers
back to an authorized excerpt and page. The earlier sample-only profile remains
available when the workspace rollout flag is disabled.

Quota counters live in PostgreSQL across workers. Generation uses the existing
SDK stream and validation stages, bounded context/output/time and zero retries.
The small server connection pool is separate from the provider request budget.
The source public corpus and Ollama vectors remain unchanged; new cloud vectors
are stored only in `docrag_demo_gemini_v1`. The bootstrap does not create remote
resources or overwrite nonempty databases.

The deployed workspace uses the text streaming API. See the [live acceptance
record](publication/WORKSPACE_RELEASE.md) for end-to-end checks and the
[local qualification](../docker/qualification/QUALIFICATION.md) for the
candidate runtime and outstanding security gates.
