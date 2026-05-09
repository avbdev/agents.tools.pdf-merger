import logging
import io
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfWriter, PdfReader
import os

# --- Logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("pdf-merger")

# --- App ---
app = FastAPI(title="PDF Merger", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:3000"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


def is_valid_pdf(file_bytes: bytes, filename: str) -> bool:
    """Check PDF magic bytes and extension."""
    if not filename.lower().endswith(".pdf"):
        return False
    # PDF magic bytes: %PDF
    return file_bytes[:4] == b"%PDF"


@app.post("/merge")
async def merge_pdfs(files: list[UploadFile] = File(...)):
    """
    Accept multiple PDF files in order, merge them, return a single PDF.
    The order of `files` in the multipart request defines the merge order.
    """
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="At least 2 PDF files are required.")

    if len(files) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 files allowed per merge.")

    writer = PdfWriter()
    total_bytes = 0

    for idx, upload in enumerate(files):
        raw = await upload.read()
        total_bytes += len(raw)

        if total_bytes > 200 * 1024 * 1024:  # 200 MB hard cap
            raise HTTPException(status_code=413, detail="Total upload size exceeds 200 MB limit.")

        filename = upload.filename or f"file_{idx}.pdf"

        if not is_valid_pdf(raw, filename):
            logger.warning("Invalid PDF rejected: %s", filename)
            raise HTTPException(
                status_code=422,
                detail=f"File '{filename}' is not a valid PDF. Only .pdf files are accepted.",
            )

        try:
            reader = PdfReader(io.BytesIO(raw))
            for page in reader.pages:
                writer.add_page(page)
            logger.info("Added %d page(s) from '%s'", len(reader.pages), filename)
        except Exception as exc:
            logger.error("Failed to read PDF '%s': %s", filename, exc)
            raise HTTPException(
                status_code=422,
                detail=f"Could not read PDF '{filename}'. The file may be corrupted or encrypted.",
            )

    # Write merged PDF to buffer
    output_buffer = io.BytesIO()
    try:
        writer.write(output_buffer)
    except Exception as exc:
        logger.error("Merge failed: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to merge PDFs. Please try again.")

    output_buffer.seek(0)
    logger.info(
        "Merge complete: %d files, %d total input bytes, %d output bytes",
        len(files),
        total_bytes,
        output_buffer.getbuffer().nbytes,
    )

    return StreamingResponse(
        output_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="merged.pdf"'},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


# --- Serve frontend static files ---
# Mount frontend at root so index.html is served at /
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
frontend_path = os.path.abspath(frontend_path)

if os.path.isdir(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
