# AI Customer Support Chatbot

Customer support demo built with Angular, FastAPI, Ollama and ChromaDB. It combines public knowledge-base answers with authenticated, user-scoped order lookup.

![TechStore chat showing a successful lookup for order #12345 and a generic not-found response for order #54321](docs/images/order-lookup-demo.png)

*The signed-in demo user can view order #12345. Order #54321 belongs to another account, so the chatbot returns no order details.*

[Download the 68-second demo (MP4)](docs/customer-support-chatbot-demo.mp4)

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

Start the backend using the quick start, then seed the demo accounts and orders:

```powershell
docker compose exec backend python -m app.seed_orders
```

Choose a disposable password when prompted. New demo accounts created in the
same run use that password. Existing demo accounts keep their passwords.

| Demo account | Order |
| --- | --- |
| `demo.alex@example.com` | `#12345` |
| `demo.sam@example.com` | `#54321` |

The seed script finds accounts by email and uses their actual database IDs.
You can rerun it without creating duplicates. If either order ID already
belongs to another account, the seed stops and leaves the existing orders in
place. All demo order data is fictional.

### Use a separate demo database

If an existing database already uses the demo order IDs, add this volume
under the backend service in a local `docker-compose.override.yml` at the
project root:

```yaml
services:
  backend:
    volumes:
      - ./backend/data/demo:/app/data
```

This puts the demo SQLite database and Chroma index in a separate directory.
Restart the backend with the override, then seed and index that directory:

```powershell
docker compose -f docker-compose.yml -f docker-compose.override.yml up -d --force-recreate backend
docker compose -f docker-compose.yml -f docker-compose.override.yml exec backend python -m app.seed_orders
docker compose -f docker-compose.yml -f docker-compose.override.yml exec backend python -m app.rag.ingest
```

To switch back to the original data directory, run:

```powershell
docker compose -f docker-compose.yml up -d --force-recreate backend
```

## Example walkthrough

1. As a guest, ask: `What warranty do the wireless headphones have?`
2. Ask a follow-up: `How much are they?`
3. Ask: `Where is order #12345?` The guest should be asked to log in.
4. Log in as `demo.alex@example.com` and repeat the order question.
5. Ask: `Who is the carrier?`
6. Ask about order `#54321` to verify that Alex cannot see Sam's order details.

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

Ingestion creates the collection on first run and recreates it on subsequent runs. The rebuild needs the embedding model and runs as a manual batch operation. Generated SQLite and Chroma data stay under `backend/data/` and are excluded from Git.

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

## Backend tests

Run the regression tests from the project root using Docker:

```powershell
docker compose build backend
docker compose run --rm --no-deps backend sh -c "python -m pip install -r requirements-test.txt && python -m unittest discover -s tests -v"
```

The six tests cover the missing-token response, LLM output validation and
fallbacks, the query limit, and RAG source ranking. They use mocked model calls
and need no running Ollama service or existing Chroma index. The
[Backend tests workflow](.github/workflows/backend-tests.yml) runs them with
Python 3.12 for pushes to `main` and pull requests targeting `main`.

## Demo limitations

The local demo uses SQLite, five-digit demo order IDs, process-local rate
limits, non-streaming responses, and a manually refreshed knowledge index.
The frontend includes Angular starter tests. The CI workflow currently
covers the backend regression suite. Further coverage could include
cross-user data isolation, guest conversation transfer, and rate limiting.

## Portfolio purpose

The project demonstrates full-stack integration, backend authorization, relational persistence, local LLM orchestration, embeddings and retrieval-augmented generation. Public store knowledge and private order access follow separate paths so that data access remains under backend control.
