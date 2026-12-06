# LLM-powered Invoice API

A Python learning project that extracts an invoice number, amount, and due date
from a PDF using FastAPI, LangChain, OpenAI, and Pydantic. Use the interactive API
page at `/docs` to upload a PDF from your browser.

## Requirements

- For local development: [uv](https://docs.astral.sh/uv/getting-started/installation/)
  and Python 3.13. uv can download Python if it is missing.
- For Docker: Docker Desktop running with Linux containers, or Docker Engine on
  Linux. You do not need Python or uv installed on the host for this option.
- For real extraction requests: an OpenAI API key with billing/credits and access
  to the model configured in `src/llmpoweredapi/main.py` (currently `gpt-6-luna`).
- Internet access to download dependencies and call OpenAI.

## 1. Get the project

```sh
git clone https://github.com/HariprakashKhp/llwpoweredapi.git
cd llwpoweredapi
```

If you downloaded a ZIP instead, extract it and open a terminal in the folder
containing `pyproject.toml` and `Dockerfile`. Run all commands below from that
folder.

## 2. Configure your API key

Copy `.env.example` to `.env`.

PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```sh
cp .env.example .env
```

Edit `.env` and replace the placeholder with your own key:

```dotenv
OPENAI_API_KEY=replace-with-your-openai-api-key
```

Keep `.env` local: Git and Docker ignore it. The example file contains only a
placeholder. Never put your real key into the README or Dockerfile.

Real extraction requests send the uploaded PDF to OpenAI and may incur API
charges. Use a sample invoice you are comfortable sending to the provider.

## 3. Run locally

```sh
uv sync --locked
uv run --locked uvicorn llmpoweredapi.main:app --host 127.0.0.1 --port 8000 --reload
```

`uv sync` creates the project's `.venv` and installs dependencies from `uv.lock`,
including pytest. You do not need to activate the environment manually.

Open [http://localhost:8000/docs](http://localhost:8000/docs). Keep the terminal
running; press **Ctrl+C** to stop the server.

## 4. Extract an invoice

On the `/docs` page:

1. Expand **POST /extract-invoice**.
2. Click **Try it out**.
3. Choose a PDF invoice in the `file` field.
4. Click **Execute**.

The endpoint accepts a multipart upload named `file` with content type
`application/pdf`. Example response (illustrative values):

```json
{
  "invoice_number": "INV-1042",
  "amount": 159900.0,
  "due_date": "2026-04-30"
}
```

The prompt asks for the final amount due, including taxes, converted from INR to
paise: INR 1,599 becomes 159900 paise. The current model represents `amount` as a
float. Missing files return HTTP 422; uploads declared with another content type
return HTTP 400.

## 5. Run with Docker

Start Docker Desktop, then confirm `docker version` shows both Client and Server.
Complete the API-key setup above, then build and run:

```sh
docker build -t llmpoweredapi:local .
docker run --rm --name llmpoweredapi -p 127.0.0.1:8000:8000 --env-file .env llmpoweredapi:local
```

Open [http://localhost:8000/docs](http://localhost:8000/docs) and upload a PDF using
the same steps as above. Docker supplies the API key at runtime; it is not baked
into the image.

To stop the container, run this in another terminal:

```sh
docker stop llmpoweredapi
```

`--rm` removes the container after it stops. Uploaded files inside that container
are also removed. Rebuild the image after changing application code.

## 6. Run the tests

```sh
uv sync --locked
uv run --locked pytest -q
```

The three endpoint tests cover a missing upload, a non-PDF upload, and successful
structured extraction. The successful request mocks the OpenAI client, so tests
do not require a real key and do not make paid API calls.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Docker cannot find `Dockerfile` | Save the file and run the build from the project root. |
| Docker cannot connect to its engine | Start Docker Desktop and wait for it to finish starting. |
| Port 8000 is occupied | For local runs, use `--port 8001`. For Docker, use `-p 127.0.0.1:8001:8000`. Open `/docs` on port 8001. |
| OpenAI authentication, quota, or model-access error | Check your key, billing/credits, and access to the configured model. Restart the server or container after updating `.env`. |
| `/` returns 404 | Open `/docs`; there is no homepage route. |

## Current scope

This is a local learning demo. It has no authentication, upload-size limit, or
automatic cleanup of local uploads. Files are saved in `uploads/` relative to the
working directory. The API checks the declared content type, not the PDF's
contents. The current schema requires every invoice field; extraction can fail
if a field is missing or unreadable. Provider failures are not yet translated
into custom API errors.

Tool references: [uv projects](https://docs.astral.sh/uv/guides/projects/) and
[Docker run](https://docs.docker.com/reference/cli/docker/container/run/).
