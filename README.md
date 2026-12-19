# PDF Chat Agent (Google ADK + Gemini File Search)

Chat with multiple PDF documents using a [Google ADK](https://google.github.io/adk-docs/) agent and the
Gemini API's built-in [File Search](https://ai.google.dev/gemini-api/docs/file-search) tool (managed RAG).

Answers come **only** from your PDFs, cite the source file, and say so when the answer is not in the documents.

```
You:   What is the hotel limit per night?
Agent: Employees may book hotels up to 450 AED per night.
       Source: travel_expense_policy.pdf

You:   And who approves a claim of 6,000 AED?
Agent: Claims above 5,000 AED (such as 6,000 AED) require approval from both the line manager
       and the department director.
       Source: travel_expense_policy.pdf

You:   I lost my laptop yesterday evening. What do I do?
Agent: A lost or stolen laptop must be reported to the IT helpdesk within 24 hours by calling extension 2040.
       Source: it_equipment_policy.pdf

You:   How many days of annual leave do I get?
Agent: I could not find that in the policy PDFs. Please check with HR.
```

## How it works

```mermaid
flowchart LR
    A[docs/*.pdf] -->|ingest.py| B[(Gemini File Search store<br/>chunked + embedded + indexed)]
    U[User question] --> C[ADK agent<br/>pdf_chat_agent]
    C -->|request + file_search tool| D[Gemini]
    D -->|searches| B
    D -->|answer + grounding chunks| C
    C --> U
```

1. **`ingest.py`** creates a File Search store, uploads every PDF in `docs/`, and waits until Google has
   split, embedded and indexed each one. The store id is saved in `store_name.txt`. Re-running it skips PDFs
   that are already in the store, so you can just drop new PDFs into `docs/` and run it again.
2. **`pdf_agent/agent.py`** defines the ADK agent. ADK has no File Search tool yet, so a small custom
   `FileSearchTool` (same pattern as ADK's built-in `google_search` tool) adds
   `types.Tool(file_search=...)` to every Gemini request. Gemini then searches all PDFs in the store itself
   and answers from the closest chunks; the chunk's file name becomes the `Source:` line.

Compared with the classic LangChain version of this project (PyPDF2 + text splitter + embeddings + FAISS),
all of the retrieval pipeline is handled by File Search, and ADK adds conversation memory (follow-up questions work).

## Project structure

```
pdf_chat_adk/
├── docs/                       PDFs to chat with (two made-up sample policies included)
├── pdf_agent/
│   ├── __init__.py
│   └── agent.py                ADK agent + FileSearchTool
├── ingest.py                   Upload PDFs to the File Search store
├── requirements.txt
├── .env.example                Copy to .env and add your API key
└── README.md
```

## Setup

Requires Python 3.10+ and a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/<your-username>/pdf_chat_adk.git
cd pdf_chat_adk
python -m venv venv
venv\Scripts\activate            # Windows (PowerShell)   |   source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
copy .env.example .env           # Windows                |   cp .env.example .env       # macOS/Linux
# then edit .env and put your key in GOOGLE_API_KEY
```

## Run

```bash
python ingest.py     # 1. upload + index the PDFs in docs/ (run again after adding PDFs)
adk web              # 2. open the link, choose pdf_chat_agent, and ask questions
```

Expected output of the first `python ingest.py`:

```
Created new store: fileSearchStores/pdfchatstore-xxxxxxxx
Already in store: nothing
[upload] it_equipment_policy.pdf ... indexed
[upload] travel_expense_policy.pdf ... indexed
Done. Store name saved in store_name.txt
```

## Notes and limitations

- **Cost:** storing files and query-time embeddings are free; indexing (embedding creation at upload) and normal
  model tokens are billed. See [File Search pricing](https://ai.google.dev/gemini-api/docs/file-search).
- **Data location:** uploaded PDFs stay in Google's File Search store until you delete them. Don't upload
  confidential documents unless that is allowed for your data.
- **Changed PDFs:** `ingest.py` skips files by name, so upload a changed PDF under a new file name.
- **"Which documents do you have?"** File Search finds text chunks, not file lists, so this question is not
  answered. A `list_documents` function tool (via an Agent-as-a-Tool setup) would add that.
- File Search and Google Search can't be used on the same agent; use separate agents if you need both.

## Tech stack

Python · Google ADK · Gemini API (`google-genai`) · Gemini File Search
