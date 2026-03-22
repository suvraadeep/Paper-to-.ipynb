<div align="center">
  <img src="images/logo-removebg.png" alt="Paper to .ipynb Logo" width="300" />
</div>

# Research Paper to .ipynb

A full-stack web application that converts research paper PDFs into fully executable, educational Jupyter notebooks using LLM-powered code generation. Upload any ML/AI paper (or paste an arXiv link), choose your preferred LLM provider, ML framework, and difficulty level, and receive a complete `.ipynb` notebook that faithfully implements the paper's core algorithms with real working code.

---

## Table of Contents

- [Features](#features)
- [Architecture Overview](#architecture-overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How It Works: The 4-Step Pipeline](#how-it-works-the-4-step-pipeline)
- [Supported Providers and Models](#supported-providers-and-models)
- [Configuration Options](#configuration-options)
- [Prerequisites](#prerequisites)
- [Setup and Installation](#setup-and-installation)
- [Running the Application](#running-the-application)
- [API Reference](#api-reference)
- [Frontend Components](#frontend-components)
- [Backend Modules](#backend-modules)
- [Environment Variables](#environment-variables)

---

## Features

- **Multi-Provider LLM Support** -- Choose from Google Gemini, Anthropic Claude, Groq, or OpenAI to power notebook generation.
- **PDF Upload or URL** -- Upload a PDF directly or paste any arXiv / direct PDF link. arXiv abstract URLs are automatically normalized to PDF download URLs.
- **Framework Selection** -- Generate notebooks in PyTorch, TensorFlow/Keras, or JAX/Flax.
- **Difficulty Levels** -- Beginner (heavy explanations), Intermediate (balanced), or Advanced (research-focused, concise).
- **Compute Mode** -- CPU mode generates a toy-scale implementation that runs on any laptop. GPU mode replicates the paper's full-scale architecture with original hyperparameters.
- **Real-Time Progress via SSE** -- Server-Sent Events stream every pipeline step (analyze, design, generate, validate) with live AI thinking visualization to the frontend.
- **Draft Download** -- Download the draft notebook while validation is still running.
- **Trending Papers** -- Browse trending papers from HuggingFace (daily, weekly, monthly, all time) and convert any of them with one click.
- **Conversion History** -- Recent conversions are stored locally in the browser and on the backend (JSON file), allowing re-download of generated notebooks.
- **Open in Colab** -- Create a GitHub Gist of the generated notebook and get a direct Google Colab link (requires a `GITHUB_TOKEN`).
- **Dark/Light Theme** -- Full dark and light mode with smooth transitions.
- **Responsive Design** -- Two-column layout on desktop, stacks gracefully on mobile.

---

## Architecture Overview

```
+------------------------------+          +-------------------------------+
|          FRONTEND            |          |           BACKEND             |
|   (Next.js 14 + React 18)   |   HTTP   |      (FastAPI + Uvicorn)      |
|                              | <------> |                               |
|  - PDF upload / URL input    |   SSE    |  - PDF download & validation  |
|  - Provider/model selection  | stream   |  - 4-step LLM pipeline        |
|  - Real-time progress UI    |          |  - Multi-provider LLM calls   |
|  - Download proxy (API route)|          |  - Notebook assembly (nbformat)|
|  - Trending papers (HF API) |          |  - History (JSON file store)  |
+------------------------------+          +-------------------------------+
                                                      |
                                                      | API calls
                                                      v
                                          +------------------------+
                                          |   LLM Provider APIs    |
                                          |  - Google Gemini       |
                                          |  - Anthropic Claude    |
                                          |  - Groq                |
                                          |  - OpenAI              |
                                          +------------------------+
```

The frontend runs on `http://localhost:3000` and the backend on `http://localhost:8000`. The frontend sends form data (PDF file or URL + configuration) to the backend. The backend streams progress events back over SSE. When finished, the frontend uses a Next.js API route at `/api/download/[jobId]` to proxy the download from the backend, ensuring the file download works with same-origin headers.

---

## Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| **Python 3.9+** | Runtime |
| **FastAPI** | Web framework with automatic OpenAPI docs |
| **Uvicorn** | ASGI server |
| **google-genai** | Google Gemini SDK |
| **httpx** | HTTP client for Claude, Groq, OpenAI API calls and PDF downloads |
| **pdfplumber** | Lightweight PDF text extraction (for providers that do not accept raw PDF bytes) |
| **nbformat** | Programmatic Jupyter notebook creation |
| **pydantic** | Request/response validation models |
| **python-dotenv** | Environment variable loading |

### Frontend
| Technology | Purpose |
|---|---|
| **Next.js 14** | React framework with App Router and API routes |
| **React 18** | UI library |
| **TypeScript** | Type-safe JavaScript |
| **Tailwind CSS 3** | Utility-first styling with custom design tokens |
| **Framer Motion** | Animations and transitions |
| **Lucide React** | Icon library |
| **clsx + tailwind-merge** | Conditional class name utility |

---

## Project Structure

```
RP_To_Jupyter/
├── backend/
│   ├── main.py                  # FastAPI app, routes, SSE streaming
│   ├── providers.py             # Multi-provider LLM abstraction (Gemini/Claude/Groq/OpenAI)
│   ├── notebook_generator.py    # 4-step pipeline: analyze → design → generate → validate
│   ├── pdf_processor.py         # PDF download utility with arXiv URL normalization
│   ├── models.py                # Pydantic models for request/response schemas
│   ├── history.py               # Thread-safe JSON-file history storage
│   ├── requirements.txt         # Python dependencies
│   └── data/
│       └── history.json         # Persisted conversion history (auto-created)
│
├── frontend/
│   ├── package.json             # Node.js dependencies and scripts
│   ├── next.config.js           # Next.js configuration
│   ├── tailwind.config.ts       # Tailwind CSS theme (custom colors, animations)
│   ├── postcss.config.js        # PostCSS configuration
│   ├── tsconfig.json            # TypeScript configuration
│   ├── .env.local.example       # Environment variable template
│   ├── public/
│   │   └── logos/               # Provider and framework brand logos (PNG/JPG/WebP)
│   └── src/
│       ├── app/
│       │   ├── layout.tsx       # Root HTML layout with metadata
│       │   ├── page.tsx         # Main application page (state management, SSE handling)
│       │   ├── globals.css      # CSS variables for dark/light themes, scrollbar styles
│       │   └── api/
│       │       └── download/
│       │           └── [jobId]/
│       │               └── route.ts   # Next.js API proxy for same-origin downloads
│       ├── components/
│       │   ├── header.tsx             # App title, subtitle, dark/light toggle
│       │   ├── pdf-upload.tsx         # Drag-and-drop PDF upload with file preview
│       │   ├── url-input.tsx          # arXiv/PDF URL text input
│       │   ├── platform-selector.tsx  # Provider buttons (Gemini/Claude/Groq/OpenAI) + model dropdown
│       │   ├── api-key-input.tsx      # API key input with show/hide toggle and provider-specific help links
│       │   ├── config-options.tsx     # Compute mode, framework, and difficulty selectors
│       │   ├── progress-display.tsx   # 4-step progress tracker, AI thinking stream, activity cards
│       │   ├── result-actions.tsx     # "Notebook Ready" screen with download button
│       │   ├── conversion-history.tsx # Recent conversions list with re-download links
│       │   └── trending-papers.tsx    # HuggingFace trending papers grid with period tabs
│       └── lib/
│           └── utils.ts               # cn() utility (clsx + tailwind-merge)
│
└── images/                      # Brand logos (duplicated in frontend/public/logos/)
```

---

## How It Works: The 4-Step Pipeline

When you click "Generate .ipynb", the backend runs a 4-step LLM-powered pipeline. Each step streams progress events to the frontend in real time via Server-Sent Events (SSE).

### Step 1: Analyze Paper

The LLM reads the research paper PDF and extracts a structured JSON analysis containing:
- Title, authors, abstract summary
- Problem statement and key insight
- All algorithms with detailed steps, inputs, outputs, and equations
- Model architecture details (type, layers, dimensions)
- Evaluation metrics, baselines, dataset info
- Key contributions and research field

For Gemini, the raw PDF bytes are sent directly. For Claude, the PDF is base64-encoded. For Groq and OpenAI, the PDF text is first extracted using `pdfplumber` since these APIs do not support PDF inputs natively.

### Step 2: Design Implementation

Using the analysis from Step 1, the LLM creates a detailed implementation plan:
- **CPU mode**: Plans a toy-scale architecture with small dimensions (e.g., embed_dim=64, num_layers=2), synthetic data, and short training runs.
- **GPU mode**: Plans the full-scale architecture using the paper's original hyperparameters, real datasets, mixed-precision training, and GPU memory management.

The plan includes model architecture specs, data generation strategy, training configuration, baseline models, and visualization plans.

### Step 3: Generate Notebook

The LLM writes the complete notebook as a JSON array of cells following a strict structure:
- **CPU mode (12 sections)**: Title, Problem Intuition, Imports, Dataset, Model Architecture, Loss Function, Baseline, Paper's Algorithm, Inference, Experiment, Visualizations, Summary.
- **GPU mode (14 sections)**: Adds GPU Setup, Data Preprocessing, Training Loop, and Full Training Run sections.

Every code cell is preceded by a detailed markdown cell explaining what the code does, why it is necessary, how it connects to the paper's algorithms, and any simplifications made.

After generation, the draft notebook is saved and a `draft_ready` event is sent to the frontend, allowing you to download the draft while validation runs.

### Step 4: Validate Code

The LLM reviews all generated cells for:
- Undefined variables
- Missing imports
- Syntax errors
- Logical flow issues
- Incomplete implementations or placeholders

It returns the corrected cells, which are assembled into the final `.ipynb` file using `nbformat`.

### JSON Repair

If the LLM returns malformed JSON at any step, the system automatically calls the LLM again with a repair prompt to fix the JSON syntax before proceeding.

---

## Supported Providers and Models

| Provider | Models | PDF Handling |
|---|---|---|
| **Google Gemini** | Gemini 2.5 Pro, Gemini 2.5 Flash, Gemini 2.0 Flash | Raw PDF bytes sent directly via the Gemini SDK |
| **Anthropic Claude** | Claude Sonnet 4, Claude 3.5 Sonnet, Claude 3.5 Haiku | PDF base64-encoded as a document block |
| **Groq** | Llama 3.3 70B, Llama 3.1 8B, Llama 4 Scout, Kimi K2 Instruct, GPT-OSS 120B/20B, Qwen3 32B | PDF text extracted via pdfplumber |
| **OpenAI** | GPT-4o, GPT-4o Mini, o3-mini, GPT-4.1, GPT-4.1 Mini | PDF text extracted via pdfplumber |

The thinking/reasoning feature (streaming the AI's thought process) is supported for Gemini (via `thinking_config`) and Claude (via `extended_thinking`).

---

## Configuration Options

### Compute Mode
- **CPU** -- Generates a toy-scale notebook with reduced dimensions, synthetic data, and short training runs. Designed to run on any laptop in under 2 minutes.
- **GPU** -- Generates a full-scale notebook with the paper's original architecture, real datasets, CUDA setup, and mixed-precision training. Intended for use on GPU-equipped machines (e.g., Google Colab, cloud instances).

### ML Framework
- **PyTorch** -- Uses `torch.nn.Module`, `torch.optim`, `DataLoader`.
- **TensorFlow** -- Uses `tf.keras.Model`, `tf.keras.layers`, `tf.data`.
- **JAX** -- Uses `flax.linen`, `optax`.

### Difficulty
- **Beginner** -- Extensive explanations, short code blocks, inline comments on every line, no advanced patterns.
- **Intermediate** -- Clear explanations assuming familiarity with basics. Balanced depth and readability.
- **Advanced** -- Concise, research-focused. Minimal hand-holding, emphasis on non-obvious technical details.

---

## Prerequisites

- **Python 3.9+** -- For the backend.
- **Node.js 18+** and **npm** -- For the frontend.
- **An API key** from at least one supported provider (Gemini, Claude, Groq, or OpenAI). The API key is entered in the browser and sent per request; it is not stored on the server.

---

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/suvraadeep/Paper-to-.ipynb.git
cd Paper-to-.ipynb
```

### 2. Backend setup

```bash
cd backend

# Create and activate a virtual environment (recommended)
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Frontend setup

```bash
cd frontend

# Install Node.js dependencies
npm install

# Create environment file
cp .env.local.example .env.local
```

The `.env.local` file contains:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

This tells the frontend where to find the backend. Change this if you deploy the backend elsewhere.

---

## Running the Application

You need to run both the backend and frontend simultaneously in separate terminals.

### Terminal 1: Start the backend

```bash
cd backend
python main.py
```

The backend starts on `http://localhost:8000`. You can access the auto-generated API docs at `http://localhost:8000/docs`.

Alternatively, use Uvicorn directly for development with auto-reload:
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Terminal 2: Start the frontend

```bash
cd frontend
npm run dev
```

The frontend starts on `http://localhost:3000`.

### Using the application

1. Open `http://localhost:3000` in your browser.
2. **Upload a PDF** by dragging it into the upload zone, or **paste a URL** (arXiv abstract links like `https://arxiv.org/abs/2401.12345` are automatically converted to PDF links).
3. **Select a provider** (Gemini, Claude, Groq, or OpenAI) and a **model** from the dropdown.
4. **Enter your API key** for the selected provider. The key is saved in your browser's localStorage for convenience.
5. **Choose your settings**:
   - Compute Mode: CPU (toy) or GPU (full-scale)
   - Framework: PyTorch, TensorFlow, or JAX
   - Difficulty: Beginner, Intermediate, or Advanced
6. Click **"Generate .ipynb"**.
7. Watch the 4-step pipeline progress in real time on the right panel, including the AI's thinking process.
8. Once complete, **download the notebook** using the download button.

---

## API Reference

All backend endpoints are served from `http://localhost:8000`.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Root endpoint. Returns API info and available endpoints. |
| `GET` | `/api/providers` | Returns available LLM providers and their models. |
| `POST` | `/api/convert` | Convert an uploaded PDF file to a notebook. Accepts multipart form data. Returns an SSE stream. |
| `POST` | `/api/convert-url` | Convert a PDF from a URL to a notebook. Accepts multipart form data. Returns an SSE stream. |
| `GET` | `/api/download/{job_id}` | Download a generated notebook by job ID. Query param `title` sets the filename. |
| `GET` | `/api/trending` | Fetch trending papers from HuggingFace. Query params: `period` (daily/weekly/monthly/all), `limit`. |
| `GET` | `/api/history` | Return all conversion history records. |
| `DELETE` | `/api/history/{job_id}` | Delete a specific history record. |
| `POST` | `/api/create-gist/{job_id}` | Create a GitHub Gist for the notebook and return a Google Colab URL. Requires `GITHUB_TOKEN` env var. |
| `GET` | `/health` | Health check endpoint. Returns `{"status": "ok"}`. |

### SSE Event Types

The `/api/convert` and `/api/convert-url` endpoints return a stream of Server-Sent Events:

| Event | Description |
|---|---|
| `progress` | Pipeline step update. Data contains `step` (1-4), `name`, `detail`, and optional `extra` metadata (analysis results, design specs, cell counts). |
| `thinking` | AI thinking/reasoning text fragment. Only emitted for providers that support thinking (Gemini, Claude). |
| `draft_ready` | Draft notebook is available for download. Data contains `job_id` and `size_kb`. |
| `complete` | Final validated notebook is ready. Data contains `job_id` and `size_kb`. |
| `error` | An error occurred. Data contains `error` message. |

### Form Data Parameters (for `/api/convert` and `/api/convert-url`)

| Parameter | Type | Default | Description |
|---|---|---|---|
| `file` | File | -- | PDF file (for `/api/convert` only) |
| `url` | String | -- | PDF URL (for `/api/convert-url` only) |
| `api_key` | String | required | Provider API key |
| `provider` | String | `gemini` | LLM provider: `gemini`, `claude`, `groq`, or `openai` |
| `model` | String | provider default | Model ID (e.g., `gemini-2.5-pro`, `gpt-4o`) |
| `framework` | String | `pytorch` | ML framework: `pytorch`, `tensorflow`, or `jax` |
| `difficulty` | String | `intermediate` | Difficulty level: `beginner`, `intermediate`, or `advanced` |
| `compute_mode` | String | `cpu` | Compute mode: `cpu` (toy-scale) or `gpu` (full-scale) |

---

## Frontend Components

| Component | File | Description |
|---|---|---|
| **Header** | `header.tsx` | Displays the "Paper to .ipynb" title with gradient text, subtitle, and a dark/light mode toggle button. |
| **PdfUpload** | `pdf-upload.tsx` | Drag-and-drop zone for PDF files. Shows file name and size when a file is selected. Supports click-to-browse. Max 30 MB. |
| **UrlInput** | `url-input.tsx` | Text input for pasting arXiv links or direct PDF URLs. |
| **PlatformSelector** | `platform-selector.tsx` | Row of provider buttons (with logos) and a model dropdown. Providers are fetched from the backend on load. |
| **ApiKeyInput** | `api-key-input.tsx` | Password input with show/hide toggle. Includes provider-specific links to get an API key. Key is persisted in localStorage. |
| **ConfigOptions** | `config-options.tsx` | Three selector groups: Compute Mode (CPU/GPU with icons), Framework (PyTorch/TensorFlow/JAX with logos), and Difficulty (Beginner/Intermediate/Advanced with color coding). |
| **ProgressDisplay** | `progress-display.tsx` | Real-time 4-step progress tracker with colored step icons, "In progress" badges, an AI Thinking Stream panel (colorized monospace text), and expandable activity cards showing analysis results, design specs, and cell counts. |
| **ResultActions** | `result-actions.tsx` | Success screen with a checkmark animation and download button. Uses the Next.js API proxy route for same-origin downloads. |
| **ConversionHistory** | `conversion-history.tsx` | Collapsible list of recent conversions with re-download links. Stored in localStorage. Shows up to 5 entries. |
| **TrendingPapers** | `trending-papers.tsx` | Grid of trending papers from HuggingFace with thumbnail images, tags, upvotes, GitHub stars, and "Convert to Notebook" buttons. Filterable by period (daily/weekly/monthly/all time). |

---

## Backend Modules

| Module | File | Description |
|---|---|---|
| **main.py** | `main.py` | FastAPI application entry point. Defines all routes, sets up CORS middleware, manages the SSE event stream generator, handles file uploads, URL downloads, history, trending papers, and Gist creation. Uses an `asyncio.Semaphore(3)` to limit concurrent pipeline runs. |
| **providers.py** | `providers.py` | Multi-provider LLM abstraction layer. Contains the provider/model registry, individual provider call functions (`_call_gemini`, `_call_claude`, `_call_groq`, `_call_openai`), a unified `call_llm()` interface, and `call_llm_with_retry()` with automatic retry on transient errors (429, 500, 503) and fast-fail on authentication errors. |
| **notebook_generator.py** | `notebook_generator.py` | The core 4-step pipeline. Contains all prompt templates (analysis, design, generation, validation) for both CPU and GPU modes, framework/difficulty/compute-mode instruction strings, JSON parsing with LLM-powered repair, notebook assembly using `nbformat`, and the main `run_pipeline()` function. |
| **pdf_processor.py** | `pdf_processor.py` | PDF download utility. Normalizes arXiv URLs (`/abs/` to `/pdf/`), downloads PDFs via httpx with redirect following, validates content type and magic bytes, and enforces a 30 MB size limit. |
| **models.py** | `models.py` | Pydantic models for request/response validation: `ConvertURLRequest`, `ProgressEvent`, `CompletionEvent`, `HistoryRecord`. |
| **history.py** | `history.py` | Thread-safe JSON-file-based history store. Supports add, get, delete, and clear operations. Stores up to 100 records in `data/history.json` with atomic writes using a temp file and `os.replace()`. |

---

## Environment Variables

| Variable | Where | Required | Description |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | Frontend `.env.local` | No | Backend URL. Defaults to `http://localhost:8000`. |
| `PORT` | Backend | No | Backend server port. Defaults to `8000`. |
| `MAX_UPLOAD_MB` | Backend | No | Maximum PDF upload size in MB. Defaults to `30`. |
| `DATA_DIR` | Backend | No | Directory for persistent data (history). Defaults to `backend/data/`. |
| `GITHUB_TOKEN` | Backend | No | GitHub Personal Access Token for the "Open in Colab" Gist creation feature. |

---

## License

This project is for educational and research purposes.
