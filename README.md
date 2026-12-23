# FastApi_OpenAI_Integration

FastAPI service for generating product descriptions and drafting catalog entries
for human review. Catalog generation works with OpenAI or a local Ollama model.

## Setup

From a fresh checkout, create an environment and start the API:

```sh
git clone https://github.com/harshjoshi23/FastApi_OpenAI_Integration.git
cd FastApi_OpenAI_Integration
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r App/requirements.txt
python -m uvicorn App.main:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080/docs` to explore the API, or check startup with
`curl -fsS http://127.0.0.1:8080/ok`.

## Provider configuration

The API starts without an OpenAI key. Health checks, API documentation and order
routes remain available. For OpenAI generation, set `OPENAI_API_KEY` in the
deployment environment or local `.env` file. Alternatively, configure Ollama
using the local demo below. Generation returns HTTP 503 when neither provider
is configured.

### Provider failure responses

`POST /product_description` returns 504 for provider timeouts, 503 for
connection, rate-limit or provider credential/permission failures, and 502 for
other provider HTTP errors. Provider messages and input notes are not included
in these error responses. A provider authentication failure is a server setup
problem, so it does not return 401 to the API caller.

Each SDK request uses a 20-second timeout with automatic retries disabled.
This reduces long waits and hidden retry traffic; the timeout is an SDK
network-operation limit, not a strict end-to-end deadline. Clients should use
bounded backoff for transient failures. Persistent 503 responses require an
operator to check provider configuration or quota. The endpoint is not
authenticated or rate-limited yet; configure those before public deployment.

Regression tests exercise the real route with simulated SDK exceptions and no
external calls: `python -m pytest tests -q`. Live provider validation still
requires a configured account and is not covered by these tests.
SDK behavior reference: [official OpenAI Python documentation](https://developers.openai.com/api/reference/python).

### Product input limits

Product names must contain 1–200 characters after trimming surrounding
whitespace. Notes may be empty and accept up to 4,000 characters after trimming.
Invalid input returns HTTP 422 before the generation provider is called; limits
also appear in `/openapi.json`. These field limits bound prompt input size,
but are not a replacement for request-body limits or caller rate limiting.

### Catalog draft workflow

Send a product to `POST /catalog/draft` through the interactive `/docs`
or with:

```sh
curl -fsS http://localhost:8080/catalog/draft \
  -H 'Content-Type: application/json' \
  -d '{"name":"Notebook","notes":"Blue cover, 80 lined pages"}'
```

The service drafts copy and asks the model to review it against the supplied
facts. Only an explicit PASS returns `ready_for_human_review`. Other verdicts
return `needs_revision`. The review is advisory and the service never publishes
copy. Each request makes at most two model calls with output token limits.
The regression suite exercises both outcomes and provider failure offline.

Build with `docker build -t catalog-workflow .` and start it locally with
`docker run --rm -p 8080:8080 -e OPENAI_API_KEY catalog-workflow`.
Supply the key through your environment. The container runs as a non-root
user, listens on `PORT` (default 8080), and serves `GET /ok` for liveness.
For a hosted demo, use Cloud Run with IAM authentication, inject the
provider key via Secret Manager, and cap instances and concurrency before
enabling generation. Keep the service private while testing.

### Run the catalog demo with a local model

Start Ollama on loopback with cloud access disabled and use an already installed
model. In a separate terminal, install the app requirements and run:

```sh
CATALOG_LOCAL_MODEL=nemotron-3-nano:4b uvicorn App.main:app --host 127.0.0.1 --port 8080
```

Open `/docs` and try `POST /catalog/draft`. This setting sends description
requests to the local Ollama API. It does not require an OpenAI key. Use a
model that supports non-thinking chat for the short review response.
