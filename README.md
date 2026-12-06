# Reported GPS Accuracy in Drone Operations (Topic ID: AUT-03)

Student: LUNTAO, TUPM-26-1947 | Course: Computer Programming 1 final project, TUP Manila

A Flask web application where registered users sign in to a protected dashboard showing statistics, three static graphs, and two playable animations for a drone operations dataset.

## Dataset
- Source: Supplemental Drone Telemetry Data and Operations Log (Kaggle) - [PASTE URL]
- License: [PASTE LICENSE FROM THE KAGGLE PAGE]
- Appears synthetic or semi-synthetic. This is disclosed here, in the paper, and on the Methodology page. Findings describe this sample only.
- Variables: GPS Accuracy (meters), Wind Speed (m/s), Altitude (meters), Application, Flight Date, Drone ID
- Unique filter: flights whose Application is Aerial Photography or Agricultural Spraying (set in `FILTER` in `analysis/pipeline.py`)
- Comparison groups: Aerial Photography vs Agricultural Spraying
- Place the CSV at `data/drone_operations_log.csv`. [If the license does not allow redistribution, write: "Download the file from the URL above, rename it, and place it here."]

## Retained from Laboratory Activity 10
Flask with Jinja2 templates, Flask-WTF validated forms with CSRF protection, Flask-SQLAlchemy (SQLite) user accounts with hashed passwords, Flask-Login sessions, `app.py`, `models.py`, `forms.py`, and a shared `base.html`.

## New in the final project
- Animated Sign Up, Sign In, and Sign Out pages
- Protected research dashboard, with protected downloads of all output files
- `analysis/pipeline.py`: load, standardize, filter, clean, analyze (NumPy statistics)
- `analysis/visuals.py`: three static graphs (PNG) and two Plotly animations (HTML)
- Run analysis button that regenerates all results

## Setup
Tested with Python 3.14.

    python -m venv venv
    venv\Scripts\Activate.ps1          # macOS/Linux: source venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env             # macOS/Linux: cp .env.example .env

Generate a key with `python -c "import secrets; print(secrets.token_hex(32))"` and paste it into `.env` as `FLASK_SECRET_KEY=...`. The account database (`instance/users.db`) is created empty on first launch.

## Run

    python app.py

Open http://127.0.0.1:5000.

## Using the application
1. Select **Sign up**, create an account, then **Sign in**. You land on the dashboard.
2. Select **Run analysis** to regenerate the results. This writes `outputs/tables/summary.json`, `data/cleaned_data.csv`, three PNG graphs to `outputs/static/`, and two HTML animations to `outputs/animations/`.
3. Scroll to **Animations** and use **Play** and **Pause**, or drag the month slider.
4. Select **Sign out** to see the confirmation page. Protected pages require signing in again.

## Known limitations
- GPS accuracy is a reported estimate, not error measured against a reference position.
- The dataset appears synthetic or semi-synthetic.
- Each row is one flight, so drift within a flight cannot be studied.
- Some months have few flights, so single-month boxes in Animation 2 are thin.