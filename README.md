# TeamMatch — Smart Hackathon Platform

A web platform that helps hackathon participants discover compatible teammates through skills, interests, and ML-assisted recommendations.

## Features
- Participant registration and login
- Participant profiles with skills and interests
- Team creation and browsing
- Join requests with accept/reject functionality
- ML-assisted team recommendations with human-readable explanations
- Organizer dashboard
- Responsive user interface

## Machine Learning
TeamMatch uses a Random Forest model to generate team compatibility recommendations.

**Important:** The training dataset is synthetic demonstration data, not real historical hackathon outcomes. Model scores are demo ranking scores, not validated probabilities of team success.

## Local Setup

Requirements: Python and pip.

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Train the recommendation model
python train_model.py

# Start the application
python app.py
```

Open http://127.0.0.1:5000

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Project Structure
- `app.py` — Flask application and routes
- `models.py` — Database models
- `matching.py` — Matching logic and ML recommendations
- `train_model.py` — Model training
- `dataset/` — Synthetic training data
- `model/` — Trained ML model
- `templates/` — HTML templates
- `static/` — CSS and static assets
- `tests/` — Matching tests

## Security
- Never commit secret keys, passwords, or private credentials.
- Configure `SECRET_KEY` using an environment variable.
- Demo accounts are not included in the public repository.

## Disclaimer
TeamMatch is a hackathon prototype. Recommendations are experimental and should not be interpreted as guaranteed team success predictions. ## Contributors
- **@r4hv**
- **@mimi0ll**
