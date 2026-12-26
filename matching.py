import os
import joblib
import pandas as pd

FEATURES = ["skill_match", "interest_match", "role_complementarity", "has_open_slot"]

def split_items(value):
    return {x.strip().lower() for x in (value or "").split(",") if x.strip()}

def build_features(user, team):
    user_skills = split_items(user.skills)
    team_skills = set()
    for member in team.members:
        team_skills |= split_items(member.skills)
    required = split_items(team.required_skills)
    interests = split_items(user.interests)
    team_interest_text = (team.project_idea or "").lower()

    missing = required - team_skills
    skill_match = int(bool(user_skills & missing)) if missing else int(bool(user_skills))
    interest_match = int(any(term in team_interest_text for term in interests)) if interests else 0
    role_complementarity = int(bool(user_skills - team_skills))
    has_open_slot = int(team.spots_left > 0)
    return {
        "skill_match": skill_match,
        "interest_match": interest_match,
        "role_complementarity": role_complementarity,
        "has_open_slot": has_open_slot,
    }

def explain(features):
    reasons = []
    if features["skill_match"]:
        reasons.append("Your skills cover at least one skill the team needs.")
    if features["interest_match"]:
        reasons.append("Your interests appear related to the team's project idea.")
    if features["role_complementarity"]:
        reasons.append("You add skills that are not already represented in the team.")
    if features["has_open_slot"]:
        reasons.append("The team has an available place.")
    if not reasons:
        reasons.append("There is limited overlap with the team's current needs.")
    return reasons

def recommend(user, teams, model_path="model/team_match_model.joblib"):
    eligible = [t for t in teams if t.spots_left > 0 and
                not any(m.user_id == user.id for m in t.memberships)]
    if not eligible:
        return []
    model = joblib.load(model_path) if os.path.exists(model_path) else None
    results = []
    for team in eligible:
        features = build_features(user, team)
        if model:
            frame = pd.DataFrame([features], columns=FEATURES)
            score = float(model.predict_proba(frame)[0][1])
            method = "Random Forest demo model"
        else:
            # Transparent fallback if model has not yet been trained.
            score = (0.4 * features["skill_match"] +
                     0.2 * features["interest_match"] +
                     0.2 * features["role_complementarity"] +
                     0.2 * features["has_open_slot"])
            method = "Transparent rule-based fallback"
        results.append({
            "team": team, "score": score,
            "percent": round(score * 100),
            "reasons": explain(features), "method": method
        })
    return sorted(results, key=lambda x: x["score"], reverse=True)
