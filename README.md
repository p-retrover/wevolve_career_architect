# Wevolve Career Architect

An intelligent, full-stack career growth platform built for the **Wevolve AI Hackathon (Jan 2026)**.

This unified system solves **Four Problem Statements** simultaneously by treating them as interconnected data challenges. Instead of building three separate tools, we engineered a single **"Skill Engine"** that powers:

1. **Smart Parsing**
2. **Job Matching**
3. **Job Discovery**
4. **Gap Analysis**

---

## 📂 Repository Structure

```plaintext
wevolve/
├── .gitignore
├── README.md
├── backend/
├── frontend/
├── data/
│   ├── mock_resumes/
│   └── mock_jobs.json
└── docs/

```

---

## ⚙️ Backend

The backend is a high-performance **FastAPI** application, structured for scalability and powered by **Poetry** for robust dependency management.

```plaintext
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── api.py           # Main router
│   │       └── endpoints/       # Parser, Matching, Analysis routes
│   ├── core/
│   │   ├── config.py
│   │   └── database.py          # SQLite + SQLAlchemy setup
│   ├── models/                  # Unified DB Models (Candidate, Job, Skills)
│   ├── schemas/                 # Pydantic Data Validation
│   └── services/
│       ├── engine.py            # Shared Skill/Gap Analysis Logic 🧠
│       └── parser.py            # Resume Extraction Logic
├── scripts/
│   └── load_real_data.py               # Populates skill taxonomy & mock jobs
├── tests/
├── pyproject.toml               # Poetry dependencies
└── poetry.lock

```

---

## 🖥️ Frontend

The frontend is a modern **React** dashboard built with **Vite** and **Tailwind CSS**. It visualizes the user's career trajectory, skill gaps, and active job matches side-by-side.

```plaintext
frontend/
├── .gitignore
├── package.json
├── vite.config.js
├── postcss.config.js
└── src/
    ├── components/
    │   ├── Dashboard.jsx
    └── services/
        └── api.js               # Axios instance

```

---

## 🚀 Getting Started

### 📂 Dataset Acquisition

This project uses real-world LinkedIn job postings to power the matching and discovery engines. You must download the dataset manually and place it in the backend directory.

**1. Download the Data:**

* **LinkedIn Dataset:** [LinkedIn Dataset](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings)
* **Mirror (Google Drive):** [Direct Link](https://drive.google.com/file/d/1LQnlwjMC9O-SuZ-Q-c9t7KAna4wuM1qg/view?usp=drive_link)

**2. Prepare the File:**
The LinkedIn download will contain a file named `postings.csv`. To ensure the backend can ingest the data:

1. Locate `postings.csv` in your downloads.
2. **Rename** the file to `jobs.csv`.
3. **Move** it into the `backend/` folder.

```plaintext
backend/
├── app/
├── jobs.csv  <-- (Renamed from postings.csv)
└── ...

```

---

### Prerequisites

* [Python 3.10+](https://www.python.org/) & [Poetry](https://python-poetry.org/)
* [Node.js 18+](https://nodejs.org/)
* **Dataset:** Ensure `backend/jobs.csv` is present (see Dataset Acquisition above).

### ⚡ Quick Start: Two-Terminal Workflow

**1. Start the Backend (Terminal 1)**

```bash
cd backend
poetry install                   # Install Python dependencies
poetry run python -m scripts.load_real_data # seed the database
# This will insert 2000 mock jobs and a complete skill dependency tree (e.g., React requires JS).
poetry run uvicorn app.main:app --reload

```

**2. Start the Frontend (Terminal 2)**

```bash
cd frontend
npm install                      # Install Node dependencies
npm run dev                      # Start Vite Dev Server

```

Access the app: [http://localhost:5173](https://www.google.com/search?q=http://localhost:5173)
Access API Docs: [http://localhost:8000/docs](https://www.google.com/search?q=http://localhost:8000/docs)



---

## 📈 Project Status

This project targets **4 Core Problem Statements** from the January 2026 Cohort:

* **Phase 1** — Architecture & Shared Data Models (Candidate/Job/Skill) ✅
* **Phase 2** — **Problem 2:** Smart Resume Parser (PDF, DOCX, JPEG, PNG etc. Extraction) ✅
* **Phase 3** — **Problem 1:** Multi-Factor Job Matching Algorithm ✅
* **Phase 4** — **Problem 3:** Dynamic Job Discovery Dashboard 🚧
* **Phase 5** — **Problem 5:** Skills Gap Analysis Engine (Roadmaps) 🚧
* **Phase 6** — Unified Dashboard & Integration 🛣️

---

## 🧑‍💻 Technical Highlights

* **Unified Logic:** A single `SkillComparator` class handles both "Job Matching" and "Gap Analysis", ensuring consistent logic across the platform.
* **Mock ML:** Uses Regex and Keyword Clustering to simulate high-accuracy resume parsing without heavy ML dependencies.
* **FastAPI + Async:** Fully asynchronous backend for high-concurrency performance.

---

## ⚠️ Known Issues

While the core engines are functional, the following issues are currently being addressed:

### **Problem Statement 4: Skill Gap "100% Ready" Bug**

* **The Issue:** Currently, the Skill Gap Analysis view for nearly all jobs displays a **100% Readiness** score regardless of the user's actual profile.
* **Technical Root:** This is due to a data normalization conflict between the LinkedIn dataset (Problem Statement 1) and our internal Skill Engine. The backend is currently defaulting to a "best-case scenario" match because it cannot yet map the unstructured LinkedIn descriptions to our structured Skill Taxonomy.

### **Filtering UI Limitations**

* **The Issue:** The current multi-select filtering interface (Location, Salary, Company, etc.) is functional but **not user-friendly**.
* **Technical Root:** The interface relies on basic pill-toggles that can clutter the screen when many options are selected. We are working on implementing a cleaner, collapsible "Advanced Filters" sidebar with search-within-filter capabilities.
