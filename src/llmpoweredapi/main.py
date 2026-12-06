import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from dotenv import load_dotenv
from pydantic import BaseModel
from base64 import b64encode
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

load_dotenv()

app = FastAPI()


class Invoice(BaseModel):
    invoice_number: str
    amount: float
    due_date: str 


@app.post("/extract-invoice")
async def extract_invoice(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    file_location = f"uploads/{file.filename}"
    os.makedirs(os.path.dirname(file_location), exist_ok=True)
    
    with open(file_location, "wb") as buffer:
        buffer.write(await file.read())

    pdf_path = Path(file_location)
    
    message = HumanMessage(
        content=[
            {
                "type": "text",
                "text": (
                    "Extract the invoice fields from the attached PDF. "
                    "Use the final amount due, including taxes. "
                    "Convert the INR total to integer paise. "
                    "Return null for any field that is missing or unreadable."
                ),
            },
            {
                "type": "file",
                "mime_type": "application/pdf",
                "filename": pdf_path.name,
                "base64": b64encode(pdf_path.read_bytes()).decode("ascii"),
            },
        ]
    )
    llm = ChatOpenAI(
        model="gpt-6-luna",
        use_responses_api=True
    )
    extractor = llm.with_structured_output(Invoice, method="json_schema", strict=True)
    result = extractor.invoke([message]).model_dump_json(indent=2)
    print(result)
    return JSONResponse(content=result)





