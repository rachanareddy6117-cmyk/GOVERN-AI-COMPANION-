# Smart Bharat — AI-Powered Civic Companion

A GenAI-powered civic platform prototype built for the **Smart Bharat** challenge
(hack2skill). Helps citizens access government services, report public issues,
track complaints, and get personalized, multilingual assistance through an
intelligent AI companion.

## Structure

```
smartbharat/
├── frontend/
│   └── index.html          # Single-file UI (HTML/CSS/JS) — dark navy + saffron/teal
│                            # theme matching the Smart Bharat poster aesthetic
├── backend/
│   ├── app.py               # Flask API: chat, services, complaints
│   ├── requirements.txt
│   └── .env.example         # Copy to .env and add your ANTHROPIC_API_KEY
├── .gitignore
└── README.md
```

## Features

- **AI Companion Chat** — conversational assistant (Claude-powered, with an
  offline rule-based fallback so the demo works without an API key)
- **Government Services Catalogue** — schemes/certificates with document
  checklists and estimated processing time
- **Issue Reporting & Tracking** — file a civic complaint and check its status
- **Multilingual-ready** — system prompt instructs the AI to reply in
  whichever language the citizen writes in

## Running locally

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env
# edit .env and add your ANTHROPIC_API_KEY (optional — fallback works without it)
python app.py
```
The API runs at `http://localhost:5000`.

### 2. Frontend

Just open `frontend/index.html` in a browser, or serve it:

```bash
cd frontend
python -m http.server 3000
```
Visit `http://localhost:3000`. The chat widget calls `http://localhost:5000/api/chat`.

## API Reference

| Method | Endpoint                  | Description                          |
|--------|----------------------------|---------------------------------------|
| GET    | /api/health                | Health check                          |
| GET    | /api/services               | List government services + categories |
| GET    | /api/services/<id>          | Get one service's details/documents   |
| POST   | /api/complaints             | File a new complaint                  |
| GET    | /api/complaints             | List complaints (optional ?citizen_id)|
| GET    | /api/complaints/<id>         | Track a complaint                     |
| POST   | /api/chat                   | Send a message to the AI companion    |

## Design notes

The UI mirrors the poster's aesthetic: deep navy/black background, saffron→teal
gradient accents (evoking the tricolor without literal flag use), a glowing
"online" AI companion chat card, and card-based service modules — built for
clarity, accessibility, and a distinct GenAI-for-governance feel rather than a
generic dashboard look.

## Next steps for a full production build

- Swap SQLite for a managed DB (PostgreSQL) and add citizen auth (OTP/Aadhaar-linked login)
- Add file/photo upload for complaint evidence
- Integrate real government open-data APIs (e.g. data.gov.in) for live service info
- Add a translation layer (e.g. Bhashini API) for true multilingual voice support
- Add admin dashboard for department staff to update complaint status
