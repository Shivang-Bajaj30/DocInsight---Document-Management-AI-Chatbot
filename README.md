# DocInsight 📄🔍

**DocInsight** is an enterprise-grade document intelligence platform designed to ingest, process, classify, and query messy real-world files (including digital/scanned PDFs, handwritten notes, images, and unstructured text files). 

Powered by a secure **Retrieval-Augmented Generation (RAG)** architecture, DocInsight extracts clean text from files (using OCR where necessary), automatically classifies them across multiple dimensions using Large Language Models (LLMs), and hosts an interactive chatbot that answers complex questions with **grounded, page-level citations** that map back to the raw source text.

---

## 📐 Architecture & Data Flow

To help you understand how files move through the application, here is the complete end-to-end data lifecycle:

```mermaid
graph TD
    %% Upload Phase
    A[User Files: PDF, PNG, JPG, TXT] -->|1. Upload Request| B[Flask API Gateway]
    B -->|2. Security checks & Magic Bytes| C{Validation Layer}
    C -->|Fail| D[400 Bad Request]
    C -->|Pass| E[Fernet Symmetric Encryption]
    E -->|Write to disk| F[Encrypted Storage: UUID.enc]
    F -->|Background task| G[Parsing & OCR Pipeline]

    %% Ingestion / Processing
    G -->|PyMuPDF / pdfplumber| H{Needs OCR?}
    H -->|Scanned / Image| I[Tesseract OCR Engine]
    H -->|Digital Text| J[Direct Text Extractor]
    I & J -->|Combined raw page texts| K[Metadata Extractor]
    
    %% Classification & Indexing
    K -->|Groq LLM Llama-3| L[Structured JSON Classifier]
    L -->|Type, Sensitivity, Topic| M[(SQLite Metadata DB)]
    K -->|Chunking & Embedding| N[Sentence-Transformers all-MiniLM-L6-v2]
    N -->|Vector Embeddings| O[(NumPy Vector DB: vectors.pkl)]

    %% Chat Phase
    P[User Question] -->|3. Query Chat Endpoint| Q{Is System Query?}
    Q -->|Yes: List Files| R[Bypass threshold & inject DB File list]
    Q -->|No: Text Query| S[Compute query embeddings]
    S -->|4. Cosine Similarity Search| O
    O -->|Top-K semantic context chunks| T[Groq LLM Synthesis]
    R & T -->|5. Filter Citations by Response text| U[Final Chatbot Response]
```

---

## ✨ Key Features

* 🚀 **Hybrid PDF Parsing**: Replaced heavy system-level Poppler dependencies with python-native `PyMuPDF` (`fitz`) and `pdfplumber` to process digital layout tables and render page visuals instantly.
* 👁️ **Tesseract OCR Integration**: Automatically fallback to `pytesseract` to scan raw text from hand-written scripts, non-searchable PDF pages, and image formats (PNG, JPG, TIFF).
* 🧠 **LLM Multi-Dimensional Classifier**: Leverages Groq's API (`llama-3.3-70b-versatile`) to generate structured JSON metadata for every document, capturing its *Document Type*, *Topic List*, *Sensitivity Level*, and *Confidence Score*.
* 📊 **Interactive Type Filters**: The Bulk Upload dashboard aggregates all unique document types dynamically and provides one-click tabs (e.g., *Invoice*, *Report*, *Contract*, *Medical*) to filter search lists in real-time.
* 💬 **Agentic RAG Chat**: Computes semantic similarity local embeddings using the `all-MiniLM-L6-v2` encoder. If a user asks questions, it returns grounded inline citations referencing specific page numbers (e.g., `[Acme_Report.pdf, p.3]`).
* 🛡️ **Response Citation Filtering**: A post-processing safety filter in the backend reads the LLM's response and purges any source references that were not actually cited or mentioned inside the final text.
* 📋 **Monospace Text Viewer**: View the exact text stored in the database for any citation page through an interactive paginated text modal (with zero sluggish image downloads or memory-heavy canvas components).
* 🎙️ **Voice input**: Real-time voice-to-text dictation integrated directly into the chat console via the browser's native Web Speech API.

---

## 🛠️ Technology Stack

| Layer | Component | Technical Library / Technology |
| :--- | :--- | :--- |
| **Frontend** | UI Framework | Next.js 15 (App Router), React, TypeScript |
| **Frontend** | Icons | Lucide React |
| **Frontend** | Design | Custom Vanilla CSS (Sleek dark mode, cards, glassmorphism) |
| **Backend** | API framework | Python Flask, Werkzeug |
| **Backend** | Background Job | Threading Executor |
| **OCR & PDF** | Document Parser | PyMuPDF (`fitz`), pdfplumber, pytesseract |
| **Embeddings** | Vector encoder | sentence-transformers (`all-MiniLM-L6-v2`) |
| **Vector DB** | Vector store | Custom NumPy Store (Saved as `vectors.pkl`) |
| **Metadata DB**| Relational store| SQLite3 (`metadata.db`) |
| **LLM Inference**| LLM API | Groq Cloud Console API (`llama-3.3-70b-versatile`) |
| **Security** | Rest Encryption | cryptography (`Fernet`) |

---

## 📂 Code Directory Structure

```text
BUILD_FAST_WITH_AI_ENGINEER_INTERN/
├── backend/
│   ├── app/
│   │   ├── api/             # API error handlers and request limiters
│   │   ├── classifier/      # LLM structured prompt and parser module
│   │   ├── db/              # SQLite database schema, connections, and helpers (metadata.db)
│   │   ├── parsers/         # PyMuPDF and pytesseract OCR page extractor
│   │   ├── rag/             # Vector store (vectors.pkl), embeddings, and agent logic (agent.py)
│   │   ├── routes/          # API endpoint blueprints:
│   │   │   ├── chat.py      # Chat history, RAG retrieval, and LLM completions
│   │   │   ├── documents.py # File uploads, metadata list, and task dispatching
│   │   │   ├── pages.py     # Endpoint to fetch raw page text/metadata
│   │   │   └── system.py    # Health status and system settings
│   │   ├── security/        # Fernet encryption, file-validation middleware, CORS config
│   │   ├── services/        # Background queue handler
│   │   └── config.py        # System env parser & settings registry
│   ├── sample_documents/    # 6 pre-seeded files (memos, medical records, invoices)
│   ├── requirements.txt     # Python backend dependencies
│   ├── run.py               # Main Flask server entry point
│   └── .env                 # Backend keys and environment configs
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── globals.css  # Global styles, dark theme, UI layouts, animations
│   │   │   ├── layout.tsx   # React global template
│   │   │   ├── page.tsx     # Chatbot page
│   │   │   └── upload/      # Bulk Upload & Knowledge Base dashboard page
│   │   ├── components/      # UI components:
│   │   │   ├── CitationThumbnail.tsx # Citation pill buttons in chat bubble
│   │   │   ├── PageModal.tsx         # Monospace copy-pasteable page text previewer
│   │   │   ├── VoiceInput.tsx        # Voice transcription component
│   │   │   └── Navbar.tsx            # Navigation bar
│   │   └── lib/             # API client wrappers and TypeScript type schemas
│   ├── package.json         # Node.js project configs
│   ├── tsconfig.json        # TypeScript configuration compiler rules
│   └── .env.local           # Frontend local environmental keys
```

---

## 🚀 Installation & Setup (Windows)

Follow these instructions to run the project locally on a Windows environment.

### Prerequisites
1. **Python 3.11+** installed. Make sure "Add Python to PATH" was selected during installation.
2. **Node.js 18+** installed.
3. **Tesseract OCR** installed on the system.

---

### Step 1: Install Tesseract OCR
To scan text from images and scanned files, you must install Tesseract.

1. Open **PowerShell as Administrator** and execute:
   ```powershell
   winget install UB-Mannheim.TesseractOCR
   ```
2. The installation default path will be:  
   `C:\Program Files\Tesseract-OCR\tesseract.exe`
3. Verify the installation by running this command in a new terminal:
   ```cmd
   "C:\Program Files\Tesseract-OCR\tesseract.exe" --version
   ```

---

### Step 2: Set Up and Start the Python Backend

1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Initialize and activate a Python Virtual Environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy the environment template to create your `.env` file:
   ```bash
   copy .env.example .env
   ```
5. Open the `.env` file in your editor and configure the parameters:
   * Enter your **Groq API Key** (`GROQ_API_KEY=gsk_...`). You can create a free key at [console.groq.com](https://console.groq.com).
   * Ensure `TESSERACT_CMD` is uncommented and points to your Tesseract binary:
     ```env
     TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
     ```
   * *Note: POPPLER_PATH is completely bypassed! The system renders PDF pages using PyMuPDF.*
6. Start the Flask server:
   ```bash
   python run.py
   ```
   *The backend server boots on `http://localhost:8000`. On its very first run, it will automatically parse, classify, and index the 6 documents located in `backend/sample_documents`.*

---

### Step 3: Set Up and Start the Next.js Frontend

1. Open a new terminal window and navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```
2. Install the Node modules:
   ```bash
   npm install
   ```
3. Copy the environment template:
   ```bash
   copy .env.local.example .env.local
   ```
4. Double check the values in `.env.local`:
   * `NEXT_PUBLIC_API_KEY` must match the `API_SECRET_KEY` configured in the backend's `.env` (the default dev fallback key is: `dev-secret-change-in-production`).
5. Run the dev server:
   ```bash
   npm run dev
   ```
6. Open your browser and navigate to: **`http://localhost:3000`**

---

## 🛡️ Security Decisions & Threat Modeling

DocInsight implements a strict **Defense-in-Depth** security model to protect corporate data assets, vector indices, and inference channels.

### 1. What We Implemented

* **MIME Magic-Byte Validation**: Raw upload streams are scanned using `python-magic` to inspect header byte signatures. Files attempting to hide scripts under fake extensions (e.g., a `.py` script renamed to `.png`) are blocked.
* **Symmetric Encryption-at-Rest**: Raw uploaded files are immediately encrypted using **Fernet (AES-128 in CBC mode with HMAC signatures)** before being written to disk. They are only decrypted in memory during the RAG parser pipeline execution.
* **UUID Obfuscation & Path Traversal Prevention**: User filenames are completely unlinked from storage filenames. Documents are saved as random UUIDs (e.g., `5a9e32a6-b52c-473d-838d-8a8bcf4b3211.enc`), preventing path traversal attacks (`../../etc/passwd`).
* **API Key Gateway Authorization**: A custom decorator (`@require_api_key`) intercepts incoming HTTP calls (except `/api/health`) and validates the request against a pre-shared secret key in the `X-API-Key` header.
* **Strict CORS Origin Isolation**: CORS is bound exclusively to the registered frontend domain (default `http://localhost:3000`) rather than being set to wildcard (`*`).
* **Request Rate Limiting**: `flask-limiter` protects ingestion and chat endpoints from denial of service (DoS) and brute force attacks.
* **Security Headers**: Injected custom headers including `X-Frame-Options: DENY` (clickjacking protection), `X-Content-Type-Options: nosniff` (MIME sniffing prevention), and cache prevention on sensitive document retrieval.

### 2. What We Considered but Skipped
* **Full Identity & Access Management (OIDC/OAuth2)**: We considered adding robust user login pages with OAuth2/OIDC providers (like Firebase or Auth0). We skipped this to preserve a lightweight, self-contained development sandbox, relying instead on key-based API authorization.
* **Anti-Virus Scanning Daemon (ClamAV)**: We considered piping incoming uploads directly through an active ClamAV daemon. This was skipped because running a system-level scanning daemon complicates cross-platform local setup on Windows/macOS.
* **Direct Cloud Envelope Encryption (AWS KMS / S3)**: We considered writing files directly to an S3 bucket with KMS envelope encryption. We skipped this to avoid external cloud infrastructure billing and keep the codebase fully runnable locally.

## 🌐 API Specification

### Document Management
* `GET /api/documents` — Lists metadata and classification results for all uploaded documents.
* `GET /api/documents/<doc_id>` — Returns metadata details for a specific document.
* `POST /api/documents/upload` — Accepts multi-part file uploads (up to 50MB per file) and queues them for processing.

### Chat & Search
* `POST /api/chat` — Accepts user query and optional `session_id`. Computes vector lookup and queries Groq. Returns answers with citation arrays.
* `GET /api/chat/sessions/<session_id>/history` — Returns full message history for a specific chat thread.

### Page Retrieval
* `GET /api/pages/<doc_id>/<page_number>` — Returns raw text and extracted tables for a specific page.
* `GET /api/pages/<doc_id>/<page_number>/image` — Serves the rendered PNG image of the requested page (for administrative verification).

---

## 🧠 LLM Prompts & RAG Strategy

1. **System Queries**: Queries containing keywords like *"show files"*, *"what documents do you have"*, or *"list my documents"* bypass the semantic search threshold (which normally cuts off scores below `0.12`). The system injects the actual SQLite file catalog directly into the prompt context so the LLM lists files accurately.
2. **Weak / Out of Context Queries**: If the query is related to documents but retrieval score is low, the system appends a `[System Note]` advising the LLM to politely guide the user to improve search parameters.
3. **Out of Scope Safeguard**: If queries are unrelated to document Q&A (e.g., *"write a python script to sort arrays"*), the LLM is instructed to refuse in order to preserve corporate agent guardrails.
4. **Citation Extraction**: The backend checks:
   ```python
   referred = [c for c in citations if c["filename"] in answer]
   ```
   This ensures that if the LLM names a file in its answer, it is shown as a citation pill. If a file is not in the text, it is omitted.

---

## 🛠️ Troubleshooting

#### 1. Tesseract OCR Error: `tesseract is not installed or it's not in your PATH`
* Ensure you installed Tesseract using `winget` or manually.
* Check that your `backend/.env` file contains the correct absolute path:
  ```env
  TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
  ```
* Restart the backend terminal to update environment variables.

#### 2. Groq LLM API Key issues / rate limits
* Create a new API key at [console.groq.com](https://console.groq.com).
* Verify `GROQ_API_KEY=gsk_...` is correctly pasted into `backend/.env` with no extra spaces.
* If you exceed free-tier API limits, the backend automatically falls back to **Extractive Answer fallback mode**, parsing local keyword matches and maintaining system availability.