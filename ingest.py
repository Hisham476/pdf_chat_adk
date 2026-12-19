"""Upload every PDF in docs/ to a Gemini File Search store (re-run safely: PDFs already in the store are skipped)."""
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")
DOCS = HERE / "docs"
STORE_FILE = HERE / "store_name.txt"

client = genai.Client()

if STORE_FILE.exists():
    store_name = STORE_FILE.read_text().strip()
    print("Using existing store:", store_name)
else:
    store = client.file_search_stores.create(config={"display_name": "pdf-chat-store"})
    store_name = store.name
    STORE_FILE.write_text(store_name)
    print("Created new store:", store_name)


already = {doc.display_name for doc in client.file_search_stores.documents.list(parent=store_name)}
print("Already in store:", sorted(already) or "nothing")


for pdf in sorted(DOCS.glob("*.pdf")):
    if pdf.name in already:
        print(f"[skip]   {pdf.name}")
        continue
    print(f"[upload] {pdf.name} ...", end=" ", flush=True)
    op = client.file_search_stores.upload_to_file_search_store(
        file_search_store_name=store_name,
        file=pdf,
        config={"display_name": pdf.name, "mime_type": "application/pdf"},
    )
    while not op.done:
        time.sleep(3)
        op = client.operations.get(op)
    print("FAILED:", op.error) if op.error else print("indexed")

print("Done. Store name saved in", STORE_FILE.name)
