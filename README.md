# ClaimSense – AI-Powered Motor Insurance Claim Investigation System

## 1. Project Overview

ClaimSense is an AI-powered motor insurance claim investigation system designed to help insurance investigators review and analyse motor insurance claims.

The system checks claim information, identifies missing documents, retrieves relevant insurance policy information, analyses claims using AI, and provides investigation recommendations.

It follows a **Human-in-the-Loop** approach, where the human investigator makes the final claim decision.

## 2. Project Objectives

- Simplify motor insurance claim investigation.
- Identify missing claim information and documents.
- Analyse claims using Artificial Intelligence.
- Retrieve relevant policy information using RAG.
- Assist investigators through an AI chatbot.
- Keep final claim decisions under human control.

## 3. Main Features

1. **Claims Dashboard:** Displays claim details and summary statistics.
2. **Claim Submission:** Allows users to submit motor insurance claim information.
3. **AI Claim Analysis:** Analyses claim information and identifies risk indicators.
4. **RAG-Based Policy Retrieval:** Retrieves relevant information from insurance policy documents.
5. **Investigation Agent:** Performs investigation steps and prepares recommendations.
6. **Investigator Chatbot:** Answers questions about selected claims.
7. **Human Approval:** Allows investigators to confirm claim status changes.
8. **Error Handling:** Displays appropriate messages when errors occur.
9. **Automated Testing:** Tests important application functions.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | Backend API development |
| Uvicorn | Runs the backend server |
| HTML | Frontend structure |
| CSS | Frontend styling |
| JavaScript | Frontend functionality |
| Ollama | Runs AI models locally |
| Qwen 2.5:3B | AI language model |
| ChromaDB | Vector database |
| Nomic Embed Text | Generates text embeddings |
| RAG | Retrieves relevant policy information |
| JSON | Stores claim information |
| Unittest | Automated testing |

## 5. Project Structure

```text
ClaimSense/
│
├── backend/
├── data/
├── frontend/
├── logs/
├── policy_documents/
├── prompts/
├── screenshots/
├── tests/
├── vector_store/
├── venv/
│
├── main.py
├── README.md
└── requirements.txt
```

## 6. Installation and Setup

### Step 1: Open the project folder

```powershell
cd C:\Users\saichandanaa\Desktop\ClaimSense
```

### Step 2: Create a virtual environment

```powershell
python -m venv venv
```

### Step 3: Activate the virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 4: Install required packages

```powershell
pip install -r requirements.txt
```

### Step 5: Download the required Ollama models

Make sure Ollama is installed and running.

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

### Step 6: Start the backend

Run this command from the project root:

```powershell
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Keep the backend terminal open while using the application.

### Step 7: Open the frontend

Open another PowerShell window and run:

```powershell
cd C:\Users\saichandanaa\Desktop\ClaimSense
Start-Process .\frontend\index.html
```

### Step 8: Check API health

Open another PowerShell window and run:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Expected result:

```text
status  service
------  -------
healthy ClaimSense API
```

## 7. Running Automated Tests

Run the following command from the project root:

```powershell
python -m unittest discover -s tests -v
```

**Verified test result:** 12 tests passed successfully.

The tests cover:

- API health endpoint.
- Home endpoint.
- Claim listing.
- Invalid