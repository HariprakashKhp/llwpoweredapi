import json
from base64 import b64decode
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from llmpoweredapi.main import Invoice, app

PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return TestClient(app)


def test_missing_file_is_rejected(client):
    response = client.post("/extract-invoice")

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "file"]
    assert error["type"] == "missing"


def test_non_pdf_is_rejected(client, tmp_path):
    response = client.post(
        "/extract-invoice",
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Only PDF files are allowed."}
    assert not (tmp_path / "uploads").exists()


def test_extract_invoice_returns_model_fields(client, tmp_path, monkeypatch):
    invoice = Invoice(
        invoice_number="INV-1042",
        amount=159900,
        due_date="2026-04-30",
    )
    extractor = MagicMock()
    extractor.invoke.return_value = invoice
    llm = MagicMock()
    llm.with_structured_output.return_value = extractor
    chat_openai = MagicMock(return_value=llm)
    monkeypatch.setattr("llmpoweredapi.main.ChatOpenAI", chat_openai)

    response = client.post(
        "/extract-invoice",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )

    assert response.status_code == 200
    assert json.loads(response.json()) == {
        "invoice_number": "INV-1042",
        "amount": 159900,
        "due_date": "2026-04-30",
    }
    assert (tmp_path / "uploads" / "invoice.pdf").read_bytes() == PDF_BYTES

    chat_openai.assert_called_once_with(model="gpt-6-luna", use_responses_api=True)
    llm.with_structured_output.assert_called_once_with(
        Invoice, method="json_schema", strict=True
    )
    message = extractor.invoke.call_args.args[0][0]
    attachment = message.content[1]
    assert attachment["filename"] == "invoice.pdf"
    assert attachment["mime_type"] == "application/pdf"
    assert b64decode(attachment["base64"]) == PDF_BYTES
