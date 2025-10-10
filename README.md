# Bankbot

A simple demo banking web application with an integrated rule + ML based chatbot (spaCy) for answering customer queries, simulating account operations, and a small admin interface for managing FAQs and viewing logs.

This repository contains a Flask web app (`app.py`), a pre-trained spaCy model directory (`bank_nlu_model/`), a small dataset for chatbot responses (`chatbot_dataset_1000_updated.csv`), and supporting templates and static assets for the UI.

## Features

- User-facing banking pages: dashboard, balance, transactions, cards, loans, branches
- Authentication for users and a separate admin area
- Chatbot API using a local spaCy text classification model plus a CSV-backed responses dataset
- Interaction logging: stores logs in `logs.db` and `chat_log.csv`, login attempts in `login_logs.csv`
- Admin dashboard to view logs and manage FAQs

## Repository layout

- `app.py` - main Flask application
- `bank_nlu_model/` - spaCy model directory (trained NLU model used by chatbot)
- `chatbot_dataset_1000_updated.csv` - dataset of intents and response templates
- `templates/` - HTML templates for the web UI
- `static/` - static assets (CSS)
- `chat_log.csv`, `login_logs.csv` - runtime CSV logs
- `logs.db` - SQLite DB for interaction logs (created at runtime)
- `requirements.txt` - Python dependencies

## Project structure

```
├── LICENSE
├── Procfile
├── README.md
├── analytics.py
├── app.py
├── bank_nlu_model
	├── attribute_ruler
	│   └── patterns
	├── config.cfg
	├── lemmatizer
	│   └── lookups
	│   │   └── lookups.bin
	├── meta.json
	├── ner
	│   ├── cfg
	│   ├── model
	│   └── moves
	├── parser
	│   ├── cfg
	│   ├── model
	│   └── moves
	├── senter
	│   ├── cfg
	│   └── model
	├── tagger
	│   ├── cfg
	│   └── model
	├── textcat
	│   ├── cfg
	│   └── model
	├── tok2vec
	│   ├── cfg
	│   └── model
	├── tokenizer
	└── vocab
	│   ├── key2row
	│   ├── lookups.bin
	│   ├── strings.json
	│   ├── vectors
	│   └── vectors.cfg
├── chat_log.csv
├── chatbot_dataset_1000_updated.csv
├── db.sqlite3
├── db.sqlite3-shm
├── db.sqlite3-wal
├── init_db.py
├── intent_distribution.png
├── login_logs.csv
├── logs.db
├── requirements.txt
├── static
	└── style.css
├── templates
	├── admin_dashboard.html
	├── admin_login.html
	├── balance.html
	├── base.html
	├── branches.html
	├── cards.html
	├── chatbot.html
	├── dashboard.html
	├── index.html
	├── loans.html
	├── login.html
	├── register.html
	└── transactions.html
├── top_user_queries.png
└── train.ipynb
```

## Quick start

Prerequisites: Python 3.10+ (project dependencies include spaCy 3.8.x and Flask 3.x). It's strongly recommended to use a virtual environment.

1. Create and activate a virtual environment (Windows PowerShell):

```powershell
python -m venv ras
.\ras\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

3. (Optional) If the `bank_nlu_model` directory is missing, train or install the model. The repo includes `bank_nlu_model/` — spaCy is expected to load it via `spacy.load("bank_nlu_model")`.

4. Run the app (development server):

```powershell
python app.py
```

The app will be available at http://127.0.0.1:5000/ or http://0.0.0.0:5000/.

## Default/test credentials

- Demo user: `fariha` / `foriha15`
- Demo admin: `admin` / `admin123`

These credentials are defined in `app.py` for demonstration purposes only. Do not use hard-coded credentials in production.

## Chatbot details

- The chatbot uses a spaCy classification model loaded from `bank_nlu_model/`.
- High-level flow:
	- Incoming messages hit `/api/chat` (POST JSON `{ "message": "..." }`) and require an authenticated user session.
	- The message is classified with spaCy's textcat (`nlp_model(message)`) and the predicted intent selects a response from `chatbot_dataset_1000_updated.csv` (loaded into `responses_dict`).
	- Confidence threshold and out-of-scope detection are applied. Certain intents trigger conversational states (e.g., `check_balance`, `transfer_money`).
	- Interactions are logged into `logs.db` and `chat_log.csv`.

If the model is unavailable the app returns a fallback message and continues working in a degraded mode.

## Admin interface

- Accessible at `/admin/login` and `/admin/dashboard` (requires admin login).
- Admins can add/update/delete FAQs (stored in `faqs.json`) and download/clear login logs.

## Dataset and model

- `chatbot_dataset_1000_updated.csv` contains intents and responses used as reply templates.
- `bank_nlu_model/` is a spaCy model folder included in the repo. If you prefer to retrain, use spaCy training scripts (not included here) and produce a compatible model directory.

## Logging and persistence

- User/admin login attempts: `login_logs.csv`
- Chat interactions: `logs.db` (SQLite) and `chat_log.csv`
- FAQs: `faqs.json`

## Dependencies

See `requirements.txt` for full pinned dependencies. Key libraries include:

- Flask 3.x
- spaCy 3.8.x
- SQLite (via Python's stdlib) for local logs

## Security notes

- This is a demo project. It uses in-memory dictionaries for user storage and hard-coded credentials. Do not use this code in production as-is.
- Remove debug flags, add proper password hashing, persistent user storage, CSRF protection, secure session management, and environment-based secret configuration before production use.

## Troubleshooting

- Error loading spaCy model: ensure `bank_nlu_model/` exists and was trained with a compatible spaCy version. You can also install or download a released spaCy model.
- Missing packages: install with `pip install -r requirements.txt`.
- Templates not rendering: verify `templates/` directory exists and contains the required HTML files used by `app.py`.

## Next steps / Improvements

- Replace in-memory user store with a real user DB and hashed passwords.
- Add unit tests for the chatbot API and routes.
- Add Dockerfile and CI pipeline for reproducible deployments.
- Add model training scripts and a small set of evaluation tests for the NLU model.

## License

This project includes a `LICENSE` file in the repository. Review it for licensing terms.

---