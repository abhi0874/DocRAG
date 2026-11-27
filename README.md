# DocRAG

DocRAG is a document Q&A workspace. Upload a PDF, ask a question in your own words, and open an answer’s citation to read the passage on its source page. Follow-up questions can draw on the same documents. When the available text cannot support an answer, DocRAG can say so.

[Try the public demo](https://docrag-demo.onrender.com/) · [GitHub repository](https://github.com/abhi0874/DocRAG) · [Production source branch](https://github.com/abhi0874/DocRAG/tree/feat/production-rag)

**Try the workspace.** Accept the hosted processing terms, register with Google or email, and upload a short, non-confidential PDF you have permission to share. Ask about a fact you can verify, open its citation, then ask about something the document omits. The server supplies the Gemini key. The free service can take about a minute to wake and can reject requests when shared capacity is exhausted.

![DocRAG sign-in screen with email and Google sign-in](docs/screenshots/sign-in.png)

## Architecture

The MONO / GLASS interface and TypeScript API run in one Next.js application. In the hosted workspace, Render runs the non-root container and Neon persists sessions, PDFs, passages and vectors. In local Ollama mode, inference and storage use a separate model pair and database. Python runs the evaluation and verification tools.

```mermaid
flowchart LR
    B["Browser · React workspace"] -->|HTTPS| R["Render · Next.js routes"]
    R --> A["Better Auth · session lookup"]
    A --> N[("Neon PostgreSQL + pgvector")]
    R -->|Owner-scoped SQL| N
    R -->|Embed or generate| G["Gemini · server-side key"]
    B -->|Loopback in local mode| L["Local Next.js routes"]
    L --> P[("Local PostgreSQL + pgvector")]
    L --> O["Ollama · cloud disabled"]
```

## From a PDF to a cited answer

```mermaid
flowchart TD
    U["Authenticated upload"] --> P["Extract text by page in a bounded worker"]
    P --> C["Split by headings with overlap"]
    C --> I["Embed and store chunks with document, owner access and page references"]
    Q["Question and selected documents"] --> A["Check access and request limits"]
    A --> V["Embed query · cosine vector search"]
    A --> K["English full-text search"]
    I --> V
    I --> K
    V --> F["Reciprocal Rank Fusion"]
    K --> F
    F --> S["Select up to six passages"]
    S --> M["Generate with numbered excerpts"]
    M --> T["Check evidence and citation references · stream to browser"]
    S -->|No passages in workspace| X["Return insufficient evidence"]
```

Both searches filter by document and access rights *before* ranking. Each contributes up to 12 candidates per document. Reciprocal Rank Fusion combines their positions with a rank constant of 60. An optional local MiniLM cross-encoder can reorder candidates before selection and falls back to hybrid order on failure. Reranking and the public answer cache default to off. Private and follow-up requests bypass that cache. The workspace checks generated evidence, emits citation-validation events and propagates cancellation when a reader stops the stream. A clickable citation identifies an excerpt; its presence alone cannot establish that the answer is complete. [Retrieval](docs/HYBRID_RETRIEVAL.md) · [Architecture and data boundaries](docs/ARCHITECTURE.md)

**Who can see a document?** Better Auth stores eight-hour sessions in PostgreSQL. The server derives the owner from the session and checks access on retrieval, citations, downloads and deletion. Guests can explore the public corpus. Signed-in users can delete their documents or account. Registration records the accepted terms and declared country. Hosted processing sends questions and excerpts to Google’s unpaid service, where human review is possible. Use local Ollama for confidential material. Hosted limits include three PDFs per account, 2 MiB per file and 30-day expiry with cleanup on a subsequent active request. [Security and consent](docs/SECURITY.md)

## What was measured

| Evidence | Result |
| --- | --- |
| Retrieval on 100 frozen PostgreSQL and FastAPI documentation questions | Recall@5 **97.5%**, mean reciprocal rank **0.973** |
| Grounding on that set | Automated correctness **97.0%**, faithfulness **1.000**, **267/267** citation occurrences supported, **20/20** unanswerable cases handled |
| Local pipeline latency, same run | Median **5.85 s**, p95 **10.26 s** |
| Local runtime qualification | **802 tests passed** (233 Python, 569 TypeScript), plus 10 SQL retrieval/isolation checks and 17 HTTP checks |
| Tracked source audit at `47343d8` | **5,758 application LOC** and **15,766 test, evaluation and verification LOC**, excluding blank and comment-only lines |

The quality run at `ddb0e0c` used 100 fresh embeddings, answers and judgments on 162 public passages. Qwen generated and judged the answers. Correctness fell from 99.0% on the earlier UI baseline to 97.0% while Recall@5 held steady. One answer explained a join but missed a foreign-key constraint outside its six excerpts. The benchmark describes local Ollama on this corpus. The benchmark used the pinned `step5-v1` prompt. The interactive workspace selects `grounded-v1` and checks quoted evidence before displaying an answer. Live Gemini acceptance used a separate synthetic PDF. [Benchmark and failure analysis](docs/gemini-repair/GROUNDING_REPAIR.md) · [Live acceptance](docs/publication/WORKSPACE_RELEASE.md)

**Load testing.** The local harness ramped over 5 seconds, held for 15 seconds and admitted two model-intensive operations at once. At 5, 20 and 50 virtual users, successful uncached streaming throughput was **1.643, 1.179 and 0.658 requests/s**, respectively. At 50 users the p95 client wait was **74.74 s**, before a p95 HTTP duration of **4.96 s**. Across all six workloads, 2,480 of 6,795 requests returned HTTP 429 (36.5%). These short runs measure queueing and admission limits on the test host. [Per-workload latency, throughput and resource measurements](docs/step10/measurements-d.md)

## Run locally

Use Node **24.22.1**, pnpm **11.25.0**, Python **3.14.6** and PostgreSQL with pgvector for the repository’s development commands. From a new checkout:

```sh
git clone --branch feat/production-rag https://github.com/abhi0874/DocRAG.git
cd DocRAG
make setup
cp -n .env.example .env
chmod 600 .env
```

| Configuration | Settings |
| --- | --- |
| Native workspace | Set `DOCRAG_WORKSPACE_ENABLED=true`, a random `BETTER_AUTH_SECRET` of at least 32 characters, `DOCRAG_APP_ORIGIN=http://localhost:8000` and `DOCRAG_LOCAL_HTTP=true`. Google OAuth additionally uses `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. |
| Local inference | Set `AI_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://127.0.0.1:11434` and `OLLAMA_DATABASE_URL` for the dedicated `docrag_ollama_v1` database. Set `DOCRAG_POSTGRES_PORT=55433` and use that port in native connection URLs. Ollama **0.40.9** uses `qwen3.8:latest` and `embeddinggemma:300m` (768 dimensions). Verify the model digests. |
| Hosted Gemini profile | `DOCRAG_DEPLOYMENT=recruiter-demo`, `AI_PROVIDER=gemini`, server-only `GEMINI_API_KEY`, HTTPS app origin and isolated `DEMO_DATABASE_URL`. The profile uses `gemini-3.5-flash-lite` and `gemini-embedding-001` (1,536 dimensions). Set `DOCRAG_GEMINI_BILLING_CONFIRMED=no-linked-account` only after verifying the key’s project. The local candidate requires `sslmode=verify-full` for Neon. |

**Native.** Follow the corpus bootstrap for a fresh database, then run the additive Drizzle migrations against the explicit local target before starting `make run-api`. For a prepared local database with its base tables, set `SECURITY_DATABASE_URL` privately to that same local target and run `node --env-file=.env --import tsx scripts/security-migrate.ts`. Open the same origin configured above. Keep personal uploads separate from frozen benchmark data. [Native bootstrap and model digests](docs/LOCAL_OLLAMA.md) · [Database migration and authentication](docs/SECURITY.md#ownership-and-migration)

**Docker.** The Compose runbook creates a private environment file for a separate database and auth secret. Run `docker compose --env-file .local/step9-compose.env up --build -d` after that setup. Compose starts an internal pgvector database, runs the migration service, then serves the app at `http://127.0.0.1:8010`. It expects Ollama at `host.docker.internal:11434`. For self-registration and personal uploads, use the [personal workspace Compose override](docs/DOCKER.md#personal-workspace-on-compose).

**Reproduce the comparison.** With the verified local corpus mapping and full Git history in place, compare the committed runs without generating answers:

```sh
.venv/bin/python -m eval.cross_version \
  --baseline eval/results/observability/ui-redesign-d/evaluation.json \
  --candidate eval/results/observability/grounding-repair-a/evaluation.json
```

To collect a new measurement with the same chunking, retrieval, reranking and prompt settings, follow the [grounding benchmark recipe](docs/BENCHMARK_STORAGE.md#reproduce-the-grounding-benchmark). The gate allows a maximum absolute decline of 0.02 in Recall@5 and faithfulness. [Comparison methodology](docs/gemini-repair/CROSS_VERSION_COMPARISON.md)

## Release status · 27 November 2026

**Public demo:** Render serves application `732f3fc`. Its release acceptance passed 29 live checks, including real Gemini Q&A, page citations, follow-ups, isolation and deletion. **Local candidate:** application `390096d`, qualification record `38eae4c`, Linux/AMD64 Node **24.22.3**, shared Zstandard **1.6.0**, UID **65532**. It has not been deployed.

**Release blocked.** The verified signed Alpine package still supplies OpenSSL `3.5.9-r1`. CVE-2026-107494 and CVE-2026-124709 remain open despite zero findings in the Alpine image scan. The source review found no application QUIC listener or client. Qualification requires a supported patched package, verification of the linked library, and new image and CI evidence. [Candidate digest and security gates](docker/qualification/QUALIFICATION.md) · [Deployed image and acceptance](docs/publication/WORKSPACE_RELEASE.md)
