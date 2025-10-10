# app.py (Final Full Version with Admin Integration)

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from datetime import datetime
import spacy
import os
import csv
import json
import random
import sqlite3
from functools import wraps

app = Flask(__name__)
app.secret_key = "srt_bank_secret_key"

# ==========================================================
# PART 1: LOAD THE NLU MODEL AND CHATBOT RESPONSES
# ==========================================================
try:
    nlp_model = spacy.load("bank_nlu_model")
    print("✅ NLU model loaded successfully.")
except IOError:
    nlp_model = None
    print("❌ Error: Could not find 'bank_nlu_model'. Please run train.py first.")

responses_dict = {}
DATASET_FILE = "chatbot_dataset_1000_updated.csv"

try:
    with open(DATASET_FILE, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if len(row) >= 4:
                intent = row[1].strip()
                response = row[2].strip()
                if not response:
                    continue
                if intent not in responses_dict:
                    responses_dict[intent] = []
                responses_dict[intent].append(response)
    print(f"✅ Loaded chatbot responses from '{DATASET_FILE}' ({len(responses_dict)} intents).")
except FileNotFoundError:
    print(f"❌ Error: '{DATASET_FILE}' not found.")
    responses_dict = {}

# ==========================================================
# PART 2: DUMMY DATA (SIMULATED BACKEND)
# ==========================================================
users = {"fariha": "foriha15"}
admin_users = {"admin": "admin123"}

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
LOGIN_LOGS_CSV = os.path.join(DATA_DIR, "login_logs.csv")
FAQS_JSON = os.path.join(DATA_DIR, "faqs.json")
LOGS_DB = os.path.join(DATA_DIR, "logs.db")
CHAT_LOG_CSV = os.path.join(DATA_DIR, "chat_log.csv")

account_profile = {"name": "Fariha", "number": "1234", "type": "Savings", "balance": 75000.00}
transactions = [
    {"date": "2025-08-20", "desc": "Zomato Order", "amount": -450.00},
    {"date": "2025-08-18", "desc": "Amazon Purchase", "amount": -2999.00},
    {"date": "2025-08-15", "desc": "Flipkart Refund", "amount": 1500.00},
    {"date": "2025-08-10", "desc": "Rent Payment", "amount": -15000.00},
]
loans_catalog = [{"type": "Personal Loan", "rate": "11.25% p.a."}, {"type": "Home Loan", "rate": "8.50% p.a."}]
cards_info = {"debit": {"status": "Active", "last4": "4321"}, "credit": {"status": "Active", "last4": "9988"}}
branches = [
    {"city": "Hyderabad", "name": "Aurora Bank - HiTech City", "address": "Plot 21, Cyber Towers", "ifsc": "AURB0000123"},
    {"city": "Bengaluru", "name": "Aurora Bank - Indiranagar", "address": "100ft Rd, HAL 2nd Stage", "ifsc": "AURB0000456"},
    {"city": "Mumbai", "name": "Aurora Bank - BKC", "address": "G Block, Bandra Kurla Complex", "ifsc": "AURB0000789"},
]

# ==========================================================
# PART 3: HELPERS
# ==========================================================
def logged_in(): return "user" in session
def admin_logged_in(): return "admin" in session

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not logged_in():
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not admin_logged_in():
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return wrapper

def append_login_log(kind, username, success):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    ua = request.headers.get("User-Agent", "-")
    header = ["timestamp", "kind", "username", "success", "ip", "user_agent"]
    exists = os.path.exists(LOGIN_LOGS_CSV)
    with open(LOGIN_LOGS_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(header)
        writer.writerow([ts, kind, username, int(bool(success)), ip, ua])

# ==========================================================
# PART 4: LOGGING FUNCTIONS
# ==========================================================
def save_chat_log(user_message, intent, bot_response):
    """Backup log into chat_log.csv"""
    file_exists = os.path.exists(CHAT_LOG_CSV)
    with open(CHAT_LOG_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "user_message", "intent", "bot_response"])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            user_message,
            intent,
            bot_response
        ])

def log_interaction(user_message, intent, entities, bot_response):
    """Save each chatbot interaction into logs.db + CSV"""
    try:
        conn = sqlite3.connect(LOGS_DB)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT,
                intent TEXT,
                entities TEXT,
                bot_response TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            INSERT INTO logs (user_message, intent, entities, bot_response)
            VALUES (?, ?, ?, ?)
        ''', (user_message, intent, json.dumps(entities), bot_response))
        conn.commit()
        conn.close()
        # 👇 Backup into CSV as well
        save_chat_log(user_message, intent, bot_response)
    except Exception as e:
        print("⚠️ Logging error:", e)

# ==========================================================
# PART 5 :USER ROUTES
# ==========================================================
@app.route("/")
def home(): 
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u, p = request.form.get("username", "").strip(), request.form.get("password", "").strip()
        if u in users and users[u] == p:
            session["user"] = u
            append_login_log("user", u, True)
            return redirect(url_for("dashboard"))
        append_login_log("user", u or "", False)
        flash("Invalid credentials. Try again.", "danger")
    return render_template("login.html")
    
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        confirm = request.form.get("confirm_password", "").strip()

        if not u or not p:
            flash("Username and password are required.", "danger")
            return redirect(url_for("register"))
        if p != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))
        if u in users:
            flash("Username already exists. Try a different one.", "warning")
            return redirect(url_for("register"))

        # Add user to dictionary
        users[u] = p
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", user=session["user"], profile=account_profile, cards=cards_info, txns=transactions)

@app.route("/chatbot")
@login_required
def chatbot():
    return render_template("chatbot.html", now=datetime.now().strftime("%d %b %Y, %I:%M %p"))

# ==========================================================
# PART 6: CHATBOT API
# ==========================================================
@app.route("/api/chat", methods=["POST"])
def api_chat():
    if "user" not in session:
        return jsonify({"reply": "Authentication error.", "intent": "error"})

    data = request.get_json() or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"reply": "Please type something.", "intent": "empty"})

    state = session.get("conversation_state")

    if state == "awaiting_account_number":
        session.pop("conversation_state")
        reply = f"💰 Your balance is ₹{account_profile['balance']:.2f}"
        return jsonify({"reply": reply, "intent": "check_balance"})

    if state == "awaiting_transfer":
        parts = message.lower().split()
        if len(parts) >= 3 and parts[0] == "send" and "to" in parts:
            try:
                amt_index = 1
                to_index = parts.index("to") + 1
                amount = float(parts[amt_index])
                recipient = " ".join(parts[to_index:])
                session.pop("conversation_state")
                transactions.append({
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "desc": f"Transfer to {recipient}",
                    "amount": -amount
                })
                reply = f"✅ ₹{amount:.2f} has been sent to {recipient}."
                log_interaction(message, "transfer_money", {}, reply)
                return jsonify({"reply": reply, "intent": "transfer_money"})
            except Exception:
                reply = "Please enter a valid transfer format: send <amount> to <recipient>"
                log_interaction(message, "transfer_money", {}, reply)
                return jsonify({"reply": reply, "intent": "transfer_money"})
        else:
            reply = "Please enter transfer details like: send 500 to name"
            log_interaction(message, "transfer_money", {}, reply)
            return jsonify({"reply": reply, "intent": "transfer_money"})

    if not nlp_model:
        reply = "Sorry, AI model not available."
        log_interaction(message, "error", {}, reply)
        return jsonify({"reply": reply, "intent": "error"})
    
    doc = nlp_model(message)
    if not doc.cats:
        reply = "I'm not sure how to help with that."
        log_interaction(message, "unknown", {}, reply)
        return jsonify({"reply": reply, "intent": "unknown"})

    predicted_intent = max(doc.cats, key=doc.cats.get)
    confidence = doc.cats[predicted_intent]

    if confidence < 0.65 or predicted_intent == "out_of_scope":
        reply = random.choice(responses_dict.get("out_of_scope", ["Sorry, I can only assist you with bank-related questions."]))
        log_interaction(message, "out_of_scope", {}, reply)
        return jsonify({"reply": reply, "intent": "out_of_scope"})

    if predicted_intent == "check_balance":
        session["conversation_state"] = "awaiting_account_number"
    elif predicted_intent == "transfer_money":
        session["conversation_state"] = "awaiting_transfer"

    reply = random.choice(responses_dict.get(predicted_intent, ["I'm not sure how to respond to that."]))
    log_interaction(message, predicted_intent, {}, reply)
    return jsonify({"reply": reply, "intent": predicted_intent})

# ==========================================================
# PART 6: ADMIN ROUTES
# ==========================================================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        u, p = request.form.get("username"), request.form.get("password")
        if u in admin_users and admin_users[u] == p:
            session["admin"] = u
            append_login_log("admin", u, True)
            return redirect(url_for("admin_dashboard"))
        append_login_log("admin", u or "", False)
        flash("Invalid admin credentials", "danger")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    flash("Logged out successfully.", "success")
    return redirect(url_for("admin_login"))

@app.route("/admin/dashboard", methods=["GET", "POST"])
@admin_required
def admin_dashboard():
    faqs = []
    if os.path.exists(FAQS_JSON):
        with open(FAQS_JSON, "r", encoding="utf-8") as f:
            faqs = json.load(f)

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_faq":
            q = request.form.get("question", "").strip()
            a = request.form.get("answer", "").strip()
            if q and a:
                new_id = len(faqs) + 1
                faqs.append({"id": new_id, "question": q, "answer": a})
                with open(FAQS_JSON, "w", encoding="utf-8") as f:
                    json.dump(faqs, f, indent=2)
                flash("FAQ added successfully", "success")
                return redirect(url_for("admin_dashboard"))
        elif action == "delete_faq":
            fid = int(request.form.get("id"))
            faqs = [f for f in faqs if f["id"] != fid]
            with open(FAQS_JSON, "w", encoding="utf-8") as f:
                json.dump(faqs, f, indent=2)
            flash("FAQ deleted", "info")
            return redirect(url_for("admin_dashboard"))
        elif action == "update_faq":
            fid = int(request.form.get("id"))
            for f in faqs:
                if f["id"] == fid:
                    f["question"] = request.form.get("question", f["question"])
                    f["answer"] = request.form.get("answer", f["answer"])
            with open(FAQS_JSON, "w", encoding="utf-8") as f:
                json.dump(faqs, f, indent=2)
            flash("FAQ updated", "success")
            return redirect(url_for("admin_dashboard"))

    logs = []
    if os.path.exists(LOGIN_LOGS_CSV):
        with open(LOGIN_LOGS_CSV, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            logs = list(reader)[-50:]

    stats = {
        "total_logs": len(logs),
        "faq_count": len(faqs),
    }

    return render_template("admin_dashboard.html", admin=session["admin"], logs=logs, stats=stats, faqs=faqs)

@app.route("/admin/logs.csv")
@admin_required
def admin_logs_csv():
    return send_file(LOGIN_LOGS_CSV, as_attachment=True)

@app.route("/admin/logs/clear", methods=["POST"])
@admin_required
def clear_logs():
    if os.path.exists(LOGIN_LOGS_CSV):
        os.remove(LOGIN_LOGS_CSV)
    flash("All login logs cleared", "warning")
    return redirect(url_for("admin_dashboard"))

# ==========================================================
# PART 7: BANK ROUTES
# ==========================================================
@app.route("/balance")
@login_required
def balance():
    return render_template("balance.html", profile=account_profile)

@app.route("/transactions")
@login_required
def transactions_page():
    running_balance = account_profile["balance"]
    txns_with_balance = []
    for txn in transactions:
        running_balance += txn["amount"]
        txn_copy = txn.copy()
        txn_copy["balance"] = running_balance
        txns_with_balance.append(txn_copy)
    return render_template("transactions.html", txns=txns_with_balance)

@app.route("/cards")
@login_required
def cards_page():
    return render_template("cards.html", cards=cards_info)

@app.route("/loans")
@login_required
def loans_page():
    return render_template("loans.html", loans=loans_catalog)

@app.route("/branches")
@login_required
def branches_page():
    return render_template("branches.html", branches=branches)

# ==========================================================
# MAIN ENTRY
# ==========================================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
