"""
Smart Bharat — AI-Powered Civic Companion
Backend API (Flask)

Endpoints:
  POST /api/chat          -> conversational AI companion (Claude API)
  GET  /api/services      -> list of government services
  GET  /api/services/<id> -> service detail + document checklist
  POST /api/complaints    -> file a new civic complaint
  GET  /api/complaints    -> list complaints (optionally filter by citizen_id)
  GET  /api/complaints/<id> -> track a specific complaint
  GET  /api/health        -> health check
"""

import os
import uuid
import sqlite3
from datetime import datetime

from flask import Flask, request, jsonify, g
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "smartbharat.db")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

SYSTEM_PROMPT = """You are the Smart Bharat AI Companion — a GenAI-powered civic assistant
for Indian citizens. You help people:
- understand and access government schemes, certificates, and licenses
- know exactly which documents are required for any application
- report civic/public issues (potholes, water leaks, streetlights, etc.)
- track the status of complaints or applications
- get answers in simple, plain language, regardless of literacy level

Be concise, warm, and practical. When a request is ambiguous, ask ONE clarifying
question. When possible, respond with clear numbered steps and mention which
document(s) are required. If the user writes in a language other than English,
reply in that same language. Never invent specific office addresses, deadlines,
or fees you are not certain about — instead tell the user how to verify them
(e.g. via the relevant department's e-Seva portal or helpline)."""


# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id TEXT PRIMARY KEY,
            citizen_id TEXT,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT,
            status TEXT DEFAULT 'submitted',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_logs (
            id TEXT PRIMARY KEY,
            citizen_id TEXT,
            message TEXT NOT NULL,
            reply TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Static reference data — government services catalogue
# ---------------------------------------------------------------------------
SERVICES = [
    {
        "id": "ration-card-renewal",
        "name": "Ration Card Renewal",
        "department": "Food & Civil Supplies",
        "description": "Renew or update your existing ration card details.",
        "documents": ["Aadhaar card", "Address proof", "Old ration card", "Passport-size photo"],
        "estimated_time": "7-10 working days",
    },
    {
        "id": "birth-certificate",
        "name": "Birth Certificate",
        "department": "Municipal Corporation",
        "description": "Apply for a new birth certificate or a certified copy.",
        "documents": ["Hospital discharge slip", "Parents' Aadhaar", "Address proof"],
        "estimated_time": "5-7 working days",
    },
    {
        "id": "income-certificate",
        "name": "Income Certificate",
        "department": "Revenue Department",
        "description": "Get an income certificate for scholarships, subsidies, or loans.",
        "documents": ["Aadhaar card", "Salary slip / self-declaration", "Address proof"],
        "estimated_time": "10-15 working days",
    },
    {
        "id": "pension-scheme",
        "name": "Senior Citizen Pension Scheme",
        "department": "Social Welfare Department",
        "description": "Apply for monthly pension benefits under state welfare schemes.",
        "documents": ["Aadhaar card", "Age proof", "Bank passbook", "Income certificate"],
        "estimated_time": "15-20 working days",
    },
]

COMPLAINT_CATEGORIES = [
    "Roads & Potholes", "Water Supply", "Streetlights", "Waste Management",
    "Drainage", "Public Safety", "Electricity", "Other",
]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "service": "smart-bharat-backend"})


@app.route("/api/services", methods=["GET"])
def list_services():
    return jsonify({"services": SERVICES, "categories": COMPLAINT_CATEGORIES})


@app.route("/api/services/<service_id>", methods=["GET"])
def get_service(service_id):
    service = next((s for s in SERVICES if s["id"] == service_id), None)
    if not service:
        return jsonify({"error": "Service not found"}), 404
    return jsonify(service)


@app.route("/api/complaints", methods=["POST"])
def create_complaint():
    data = request.get_json(force=True) or {}
    category = data.get("category")
    description = data.get("description")
    if not category or not description:
        return jsonify({"error": "category and description are required"}), 400

    complaint_id = str(uuid.uuid4())[:8]
    now = datetime.utcnow().isoformat()
    db = get_db()
    db.execute(
        "INSERT INTO complaints (id, citizen_id, category, description, location, status, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (complaint_id, data.get("citizen_id", "anonymous"), category, description,
         data.get("location", ""), "submitted", now, now),
    )
    db.commit()
    return jsonify({"id": complaint_id, "status": "submitted", "created_at": now}), 201


@app.route("/api/complaints", methods=["GET"])
def list_complaints():
    citizen_id = request.args.get("citizen_id")
    db = get_db()
    if citizen_id:
        rows = db.execute("SELECT * FROM complaints WHERE citizen_id = ? ORDER BY created_at DESC", (citizen_id,)).fetchall()
    else:
        rows = db.execute("SELECT * FROM complaints ORDER BY created_at DESC").fetchall()
    return jsonify({"complaints": [dict(r) for r in rows]})


@app.route("/api/complaints/<complaint_id>", methods=["GET"])
def get_complaint(complaint_id):
    db = get_db()
    row = db.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    if not row:
        return jsonify({"error": "Complaint not found"}), 404
    return jsonify(dict(row))


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True) or {}
    message = (data.get("message") or "").strip()
    citizen_id = data.get("citizen_id", "anonymous")

    if not message:
        return jsonify({"error": "message is required"}), 400

    reply = generate_ai_reply(message)

    db = get_db()
    db.execute(
        "INSERT INTO chat_logs (id, citizen_id, message, reply, created_at) VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4())[:8], citizen_id, message, reply, datetime.utcnow().isoformat()),
    )
    db.commit()

    return jsonify({"reply": reply})


@app.route("/api/info", methods=["GET"])
def info():
    """Diagnostic info (does not expose secret keys)."""
    return jsonify({
        "anthropic_configured": bool(ANTHROPIC_API_KEY),
        "anthropic_model": ANTHROPIC_MODEL,
        "db_path_exists": os.path.exists(DB_PATH)
    })


def generate_ai_reply(message: str) -> str:
    """Call the Anthropic API if a key is configured, otherwise fall back
    to a simple rule-based responder so the demo still works offline."""
    if ANTHROPIC_API_KEY:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
            resp = client.messages.create(
                model=ANTHROPIC_MODEL,
                max_tokens=500,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": message}],
            )
            return "".join(block.text for block in resp.content if block.type == "text")
        except Exception as exc:  # noqa: BLE001
            return f"(AI service error, showing fallback) {fallback_reply(message)}"
    return fallback_reply(message)


def fallback_reply(message: str) -> str:
    text = message.lower()
    if "ration" in text:
        return ("For Ration Card services you'll need: Aadhaar card, address proof, "
                "old ration card, and a passport photo. Processing usually takes 7-10 working days.")
    if "complaint" in text or "pothole" in text or "streetlight" in text:
        return ("I can help you file a complaint. Please share the category "
                "(e.g. Roads, Water Supply, Streetlights) and a short description with location.")
    if "certificate" in text:
        return ("Which certificate do you need — birth, income, or caste? "
                "I can list the required documents and processing time.")
    return ("I'm here to help with government services, document checklists, "
            "and civic issue reporting. Could you tell me a bit more about what you need?")


init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
