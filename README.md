# AI Customer Support Chatbot

Customer support demo built with Angular, FastAPI, Ollama and ChromaDB. It combines public knowledge-base answers with authenticated, user-scoped order lookup.

## Features

- Angular chat UI with source display, loading states and authentication.
- RAG over product, shipping, returns and warranty documents.
- LLM intent classification and conversation-aware query rewriting.
- Guest conversations that can be transferred on registration or login.
- JWT authentication with bcrypt password hashing.
- Orders and authenticated conversation history filtered by user ID.
- Configurable per-IP limits for login, registration and chat.
- JSON application logs with request IDs and HTTP/LLM durations.
- Docker Compose for the backend and frontend; Ollama runs on the host.

## Architecture

```mermaid
flowchart TD
    UI[Angular UI] --> API[FastAPI]
    API --> Intent[LLM intent classifier]
    Intent -->|knowledge| Rewrite[Query rewriting]
    Rewrite --> RAG[ChromaDB retrieval]
    RAG --> Answer[Ollama answer generation]
    Intent -->|order status| Auth[Authentication and user-scoped DB lookup]
    Auth --> OrderAnswer[Ollama answer from authorized order fields]
    API --> DB[(SQLite: users, conversations, messages, orders)]
    KB[Markdown knowledge base] --> Ingest[Explicit ingestion command]
    Ingest --> RAG
```

Authorization is enforced by backend queries, independently of the LLM. Order data is not stored in the public knowledge-base index.

## Prerequisites

- Docker Desktop with Docker Compose.
- Ollama installed and available to Docker on the host.
- Sufficient resources for the selected local models. Model performance depends on your machine.
- Python 3 for the local secret-generation example below, or another secure way to generate a random secret.

The default models are `qwen3:8b` and `nomic-embed-text`:

```sh
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

Make sure Ollama is running. If it is not already running as an application/service, start it with `ollama serve`.

## Quick start (PowerShell)

Clone and enter the repository:

```powershell
git clone https://github.com/catalinavnt/CustomerSupportChatbot.git
cd CustomerSupportChatbot
Copy-Item backend/.env.example backend/.env
```

Generate a JWT signing secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the generated value after `JWT_SECRET_KEY=` in `backend/.env`. Do not commit this file. The backend refuses to start if the secret is missing or shorter than 32 bytes.

Build and start the application:

```powershell
docker compose up -d --build
```

Build the knowledge-base index before asking RAG questions:

```powershell
docker compose exec backend python -m app.rag.ingest
```

| Service | Local address |
| --- | --- |
| Frontend | http://localhost:4200 |
| Backend status | http://localhost:8000/ |
| API documentation | http://localhost:8000/docs |

Compose uses `http://host.docker.internal:11434` for Ollama. On your host, check that Ollama can actually be reached from Docker. The frontend currently targets `http://localhost:8000`; this setup is intended for local use.

## Demo orders

On a **fresh demo database**, register two disposable accounts through the UI or `/docs` before seeding orders. The current seed script assigns order `12345` to user ID `1` and order `54321` to user ID `2`; it does not create user accounts or look them up by email.

```powershell
docker compose exec backend python -m app.seed_orders
```

Use the first account to ask about order `12345`, then ask about `54321` to demonstrate user-scoped access. On an existing database, confirm the user IDs first. The seed script replaces these two demo orders when run again. All seeded order data is fictional.

## Example walkthrough

1. As a guest, ask: `What warranty do the wireless headphones have?`
2. Ask a follow-up: `How much are they?`
3. Ask: `Where is order #12345?` The guest should be asked to log in.
4. Log in with the first seeded demo user and repeat the order question.
5. Ask: `Who is the carrier?`
6. Request the other demo user's order to demonstrate access isolation.

## Configuration

Copy `backend/.env.example` to `backend/.env` and set:

| Variable | Purpose / default |
| --- | --- |
| `JWT_SECRET_KEY` | Required random signing secret; no default |
| `OLLAMA_BASE_URL` | Host default `http://localhost:11434`; overridden by Compose |
| `OLLAMA_MODEL` | `qwen3:8b` |
| `EMBEDDING_MODEL` | `nomic-embed-text` |
| `CHROMA_PATH` | `data/chroma` |
| `LOGIN_RATE_LIMIT_PER_MINUTE` | `5` |
| `REGISTER_RATE_LIMIT_PER_MINUTE` | `3` |
| `CHAT_RATE_LIMIT_PER_MINUTE` | `10` |
| `LOG_LEVEL` | `INFO` |

CORS currently allows `http://localhost:4200` and `http://127.0.0.1:4200` in `app/main.py`. The `FRONTEND_URL` variable is currently not wired into that allowlist.

Rate limits apply per client IP and endpoint over a rolling 60-second window. Failed requests count. Exceeding a limit returns HTTP `429` and a `Retry-After` header. Clients sharing an IP share its quota. Counters are process-local and reset on restart; multiple workers or replicas require a shared limiter or gateway. Configure trusted proxy addresses correctly if deploying behind a proxy.

Application logs contain request IDs, route/status metadata, durations and error types. They do not deliberately include prompts, answers, passwords or tokens. Review server/proxy access logging separately.

## Knowledge base and maintenance

Edit Markdown documents in `backend/knowledge/`, then rerun:

```powershell
docker compose exec backend python -m app.rag.ingest
```

Ingestion recreates the collection; it is not an incremental or atomic index update. It needs the embedding model to be available. Generated SQLite and Chroma data stay under `backend/data/` and are excluded from Git.

Backend source is copied into its Docker image. After changing Python code, rebuild it:

```powershell
docker compose up -d --build backend
```

Inspect application logs:

```powershell
docker compose logs --tail 100 backend
```

Stop the containers with `docker compose down`. The bind-mounted local data remains on disk.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Backend status |
| POST | `/chat` | Guest or authenticated chat |
| POST | `/auth/register` | Registration and optional guest conversation transfer |
| POST | `/auth/login` | Login and optional guest conversation transfer |
| GET | `/conversations/{conversation_id}/messages` | Authenticated owner's history |

Use `/docs` for request schemas and manual API testing.

## Development and verification status

This is a portfolio demo, not a production-ready deployment. The repository currently has Angular starter tests, but no backend test suite or CI workflow. Some starter test expectations still need adapting to the application. Do not treat their presence as a passing verification suite.

Recommended next work:

- Automated tests for authentication, user isolation, guest transfer and rate limits.
- Stronger validation of LLM classifier/query-rewriter output shapes.
- Correct missing-token handling on the protected history endpoint.
- Reliable demo account seeding independent of numeric user IDs.
- Global retrieval-result ranking before source selection.
- Frontend session-state handling when authentication changes.

Other demo constraints include SQLite persistence, five-digit demo order IDs, non-streaming LLM responses and manual index refresh. Prompts encourage grounded answers but do not guarantee factual correctness. This clean publication commit does not claim that Docker startup or live Ollama responses were verified on a clean machine.

## Portfolio purpose

The project demonstrates full-stack integration, backend authorization, relational persistence, local LLM orchestration, embeddings and retrieval-augmented generation. Public store knowledge and private order access follow separate paths so that data access remains under backend control.
