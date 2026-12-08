"""Reading Bondhu — Flask API + চ্যাট পেজ
চালানো: python app.py
তারপর http://127.0.0.1:5000 খুললেই চ্যাট বক্স আসবে।
API: POST /chat {"message": "...", "session_id": "..."} -> {"reply": "..."}
Google Sites-এ বসাতে: Insert > Embed > Embed code-তে
<iframe src="https://YOUR-RENDER-URL" width="100%" height="600"></iframe>
"""
import os
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from agent import reply

app = Flask(__name__)
CORS(app)  # Google Sites (আলাদা ডোমেইন) থেকে ডাকার জন্য দরকার

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"status": "ok"})

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    session_id = str(data.get("session_id", "default")).strip() or "default"
    if not message:
        return jsonify({"error": "message পাঠান"}), 400
    return jsonify({"reply": reply(message, session_id)})

@app.route("/orders")
def orders():
    # ডেমো: জমা হওয়া অর্ডার দেখা। লাইভে এখানে লগইন যোগ করতে হবে।
    import sqlite3
    from agent import DB_PATH, init_db
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT order_id, customer_name, phone, payment, grand_total, status, created_at FROM orders ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
