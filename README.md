# Reported GPS Accuracy in Drone Operations (Topic ID: AUT-03)

Student: LUNTAO, TUPM-26-1947 | Course: Computer Programming 1 final project

## Dataset (fill in after approval)
- Source: Supplemental Drone Telemetry Data, Drone Operations Log (Kaggle). URL: `<paste>`; license: `<paste>`
- Appears synthetic or semi-synthetic; disclosed here, in the paper, and on the Methodology page.
- Variables: GPS Accuracy (meters), Wind Speed (m/s), Altitude (meters), Application, Flight Date, Drone ID.
- Unique filter: set `FILTER` in `analysis/pipeline.py` (default: Aerial Photography and Agricultural Spraying).
- Put the CSV at `data/drone_operations_log.csv`.

## Retained from Activity 10
Flask, Jinja2 templates, Flask-WTF forms, Flask-SQLAlchemy (SQLite), Flask-Login, `app.py`, `models.py`, `forms.py`, shared `base.html`. **Merge your own Activity 10 code over these files if it differs.**

## New in the final project
Animated Sign In / Sign Up / Sign Out pages, protected dashboard, `analysis/pipeline.py` (load, standardize, filter, clean, analyze), protected output downloads, Run analysis button.

## Setup
```
python -m venv venv
venv\Scripts\Activate.ps1          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env             # macOS/Linux: cp .env.example .env
```
Generate a key with `python -c "import secrets; print(secrets.token_hex(32))"` and paste it into `.env` as `FLASK_SECRET_KEY`. The account database (`instance/users.db`) is created empty on first launch.

## Run
```
python app.py
```
Open http://127.0.0.1:5000. Select **Sign up**, create an account, sign in, then select **Run analysis** on the dashboard to regenerate results (`outputs/tables/summary.json`, `data/cleaned_data.csv`).

## Known limitations / to do
- Static graphs and animations are not built yet (`outputs/static/`, `outputs/animations/`).
- GPS accuracy is a reported estimate, not error against a reference position.
