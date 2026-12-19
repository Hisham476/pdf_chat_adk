"""ADK agent that answers questions from PDFs indexed in a Gemini File Search store."""
from pathlib import Path
from google.adk import Agent
from google.adk.tools.base_tool import BaseTool
from google.genai import types

MODEL = "gemini-3.5-flash"
STORE_FILE = Path(__file__).parent.parent / "store_name.txt"   # written by ingest.py
if not STORE_FILE.exists():
    raise FileNotFoundError("store_name.txt not found. Run `python ingest.py` first to upload the PDFs.")
STORE_NAME = STORE_FILE.read_text().strip()


class FileSearchTool(BaseTool):
    """ADK has no File Search tool yet, so we make one (same pattern as ADK's own google_search tool)."""

    def __init__(self, store_name: str):
        super().__init__(name="file_search", description="Searches the uploaded PDF documents.")
        self.store_name = store_name

    async def process_llm_request(self, *, tool_context, llm_request):
        # ADK calls this just before every Gemini call: we add "File Search on our store" to the request.
        # Gemini then searches the PDFs itself; no Python function of ours runs.
        llm_request.config = llm_request.config or types.GenerateContentConfig()
        llm_request.config.tools = llm_request.config.tools or []
        llm_request.config.tools.append(
            types.Tool(file_search=types.FileSearch(file_search_store_names=[self.store_name]))
        )

root_agent = Agent(
    name="pdf_chat_agent",
    model=MODEL,
    instruction="""You answer questions about company policies using ONLY the PDF documents you find with File Search.
- If the answer is not in the documents, reply exactly: "I could not find that in the policy PDFs. Please check with HR."
- Keep answers short and give the exact numbers from the documents.
- End every answer with a line "Source:" followed by the PDF file name(s) you used.""",
    tools=[FileSearchTool(STORE_NAME)],
)