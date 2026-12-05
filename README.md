# 💊 Daroona | دارونا

**A local AI-powered Persian medication information assistant**

Daroona helps Persian-speaking users identify medication from packaging images, search medicine names, ask questions in Persian, listen to responses, and organize medication reminders.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B)
![Ollama](https://img.shields.io/badge/LLM-Ollama-black)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-336791)
![Language](https://img.shields.io/badge/Language-Persian-teal)

## Overview

Daroona combines optical character recognition (OCR), retrieval-augmented generation (RAG), local language models, offline speech synthesis, and medication scheduling in a Persian-friendly interface.

The application is designed around local inference rather than paid cloud AI APIs.

## Features

- **Medicine identification:** upload an image, capture one with a camera, or manually search for a medicine.
- **OCR and confirmation:** extract packaging text with PP-OCRv5, rank matching medicines, and let the user confirm the correct result.
- **Persian RAG chatbot:** retrieve relevant medication information from PostgreSQL and pgvector before generating an answer with a local Persian language model.
- **Conversational memory:** support follow-up questions about the selected medicine and detect medicine names in text-only conversations.
- **Grounded responses:** display compact source references and instruct the model to acknowledge insufficient information.
- **Suggested questions:** help users explore common medication topics.
- **Offline text-to-speech:** read answers and suggested questions aloud with Piper's Persian Amir voice, with adjustable playback speed.
- **Persistent chat history:** restore, rename, and delete conversations.
- **Medication scheduling:** enter prescribed doses and times using a compact Jalali (Persian) calendar.
- **Reminders:** desktop notifications, audible alarms, and an in-app reminder card with a stop-alarm control.
- **Persian-friendly UI:** right-to-left text, sidebar navigation, and a light blue/green interface.

## Technical architecture

![Daroona technical architecture](assets/architecture.png)

```mermaid
flowchart TD
    U["Persian Streamlit interface"] --> I["Image upload / camera"]
    U --> M["Manual medicine search"]
    U --> Q["Text questions"]
    I --> O["PP-OCRv5"]
    O --> C["Medicine matching and confirmation"]
    M --> C
    C --> R["RAG + conversational context"]
    Q --> R
    R --> E["Ollama embeddings"]
    E --> V["PostgreSQL + pgvector"]
    V --> R
    R --> L["Gemma 3 Persian via Ollama"]
    L --> A["Persian answer + sources"]
    A --> T["Piper TTS — Amir"]
    U --> H["PostgreSQL chat history"]
    U --> S["Medication schedule / Jalali calendar"]
    S --> N["Reminder worker / notification / alarm"]
```

### Knowledge base

The dataset was collected from [Boroshor](https://boroshor.ir/) for the project.

| Metric | Value |
|---|---:|
| Medicine articles collected | 1,658 |
| Text chunks generated | 21,490 |
| Embedding dimensions | 768 |

Data pipeline: crawl medicine articles → clean Persian text → split with LangChain's RecursiveCharacterTextSplitter → generate embeddings with Ollama → store in PostgreSQL with pgvector → retrieve relevant chunks using cosine distance.

The above counts refer to the development dataset, not a verified clinical coverage claim. Source articles may change.

## Technology stack

| Component | Technology |
|---|---|
| Application | Python 3.11, Streamlit |
| OCR | PaddleOCR / PP-OCRv5 |
| Text splitting and embeddings | LangChain, OllamaEmbeddings, EmbeddingGemma (768 dimensions) |
| Local language model | `mshojaei77/gemma3persian:latest` via Ollama |
| Retrieval | PostgreSQL, pgvector, psycopg, NumPy |
| Offline speech synthesis | Piper, Persian Amir voice |
| Calendar | jdatetime |
| Alarm and notifications | Pygame, winotify |
| Development environment | Windows, PyCharm; PostgreSQL on Ubuntu |

## Getting started

### Prerequisites

- Python 3.11 and Git
- Ollama installed and running locally
- PostgreSQL with pgvector installed
- The required PP-OCRv5, embedding and Piper voice model files
- Windows for the original desktop reminder implementation

### 1. Clone and install dependencies

After cloning this repository, open its root directory in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Prepare Ollama

```powershell
ollama pull mshojaei77/gemma3persian:latest
ollama pull embeddinggemma:latest
ollama list
```

The development embedding model is `embeddinggemma:latest`. Confirm it matches `src/embeddings.py`. Use the same model for indexing and querying; changing it requires rebuilding the vectors.

Start Ollama if it is not already running.

### 3. Configure PostgreSQL

Install pgvector on your PostgreSQL server. From an administrator connection to PostgreSQL, create the application role and database if they do not already exist:

```sql
CREATE ROLE medicine LOGIN;
CREATE DATABASE medicine_db;
```

Set a strong password for the role privately using your database administration tool (or `\password medicine` in psql). Connect to `medicine_db` as an administrator and execute [schema.sql](schema.sql), which enables pgvector, creates the seven application tables, indexes and grants permissions to the `medicine` role. It requires that the role already exists.

The supplied schema reconstructs the medicine and chunk table definitions from the project code; compare those definitions with the original ingestion schema before importing data. It is an initialization script, not a migration for an existing database.

Copy and configure your environment:

```powershell
Copy-Item .env.example .env
```

```dotenv
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=medicine_db
DB_USER=medicine
DB_PASSWORD=your_password
```

Replace the placeholder with your actual password locally. If PostgreSQL runs on Ubuntu/WSL, use its reachable address from Windows. Never commit your private `.env`.

Test the connection from the project root:

```powershell
python -m scripts.test_connection
```

### 4. Populate the knowledge base

The schema creates empty tables, not the medication dataset. Use the existing crawler and ingestion scripts in `scripts/` to collect permitted data, clean and chunk the articles, populate the medicine and chunk tables, and generate 768-dimensional embeddings. Raw third-party data and model weights are not bundled. Respect the source site's access rules and redistribution terms.

### 5. Prepare local models

PaddleOCR manages its model cache. Place the Piper Persian Amir voice files in the project’s local `models/` folder (or use the location configured in `src/tts.py`):

```text
models/
├── fa_IR-amir-medium.onnx
└── fa_IR-amir-medium.onnx.json
```

Keep the model and its matching configuration together. Initial model downloads may require internet access; inference is intended to run locally once the files are installed.

### 6. Launch the app and reminder worker

From the project root:

```powershell
python -m streamlit run app.py
```

Open the local URL printed by Streamlit.

In a second PowerShell terminal, with the virtual environment activated:

```powershell
python reminder_worker.py
```

Keep the worker running for scheduled notifications and alarms. Desktop audio and notifications must be enabled.

## Project structure

```text
Daroona/
├── .streamlit/
│   └── config.toml
├── assets/
│   └── architecture.png
├── scripts/
├── src/
├── app.py
├── reminder_worker.py
├── schema.sql
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Local-only directories: `models/`, `data/`, `.venv/` and the private `.env` file.

## Usage

1. Upload or capture a medicine image, search its name, or ask a text question.
2. Confirm the matching medicine when prompted.
3. Ask questions in Persian and explore suggested follow-ups.
4. Listen to the response or review its source reference.
5. Reopen past conversations using the sidebar.
6. Optionally create a medication reminder using your prescribed dosage and schedule.

## Limitations and safety

Daroona is an educational software project, not a validated medical device or a substitute for a doctor or pharmacist. OCR, medicine matching, retrieval, and language model outputs can be incorrect. Users should verify the medicine name, strength, instructions and dosage against the package and professional guidance.

Medication reminders are based on user-entered instructions, not AI-generated prescriptions. Do not rely on the app as your only reminder for critical medication.

Speech-to-text was explored during development but is not included in the current release.

## Data and acknowledgments

Thanks to Boroshor, PaddleOCR, Ollama, the Gemma 3 Persian model community, LangChain, PostgreSQL, pgvector, Streamlit, Piper and the Persian Amir voice contributors.

Third-party data and model weights are subject to their respective terms and licenses. The source code's license does not grant rights to redistribute those assets.

## 📬 Contact

**Developer:** Adnan Akbari

- **Email:** [adnanakbari@outlook.com](mailto:adnanakbari@outlook.com)
- **GitHub:** [Adnan-Akbari04](https://github.com/Adnan-Akbari04)
- **LinkedIn:** [Adnan Akbari](https://www.linkedin.com/in/adnan-akbari/)

Feel free to reach out for feedback, collaboration, or questions about Daroona.

---

⭐ If you find this project useful, consider giving it a star!

---

**Daroona — making medication information more accessible in Persian.**
