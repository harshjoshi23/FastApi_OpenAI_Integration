# FastApi_OpenAI_Integration

A FastAPI application integrated with OpenAI's ChatGPT to generate product descriptions.


## Overview
This project builds a RESTful API using FastAPI and integrates it with OpenAI's ChatGPT to generate rich product descriptions with emojis. It includes endpoints for basic API testing and product description generation.


## Features
- **Setting Up FastAPI Server**: Created a FastAPI application with endpoints `/ok`, `/hello`, `/orders`, `/orders_pydantic`, and `/product_description`.
- **OpenAI Integration**: Integrated OpenAI's ChatGPT to generate product descriptions, though currently using a mock response due to a quota limit.
- **Testing**: Implemented a `test.py` script to test all endpoints, with error handling for robustness.
- **Results**:
  - Basic endpoints (`/ok`, `/hello`, `/orders`, `/orders_pydantic`) work successfully, returning `200 OK` responses.
  - The `/product_description` endpoint is functional with a mock response, pending resolution of the OpenAI quota limit.

## Setup
1. **Clone the Repository**:
   ```bash
   git clone https://github.com/harshjoshi23/FastApi_OpenAI_Integration.git
   cd FastApi_OpenAI_Integration
## Provider configuration

The API starts without an OpenAI key. Health checks, API documentation and order
routes remain available. Product generation returns HTTP 503 until
`OPENAI_API_KEY` is set in the deployment environment or local `.env` file.
The provider client is created only for a generation request and closed after
that request. From the repository root, run `uvicorn App.main:app`.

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
