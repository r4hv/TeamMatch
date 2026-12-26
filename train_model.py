from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score

FEATURES = ["skill_match", "interest_match", "role_complementarity", "has_open_slot"]

def main():
    rng = np.random.default_rng(42)
    n = 3000
    X = pd.DataFrame({
        "skill_match": rng.integers(0, 2, n),
        "interest_match": rng.integers(0, 2, n),
        "role_complementarity": rng.integers(0, 2, n),
        "has_open_slot": rng.integers(0, 2, n),
    })
    # Synthetic labels from a transparent rubric, with modest noise.
    score = (0.40 * X.skill_match + 0.20 * X.interest_match +
             0.20 * X.role_complementarity + 0.20 * X.has_open_slot)
    probabilities = np.clip(score + rng.normal(0, 0.08, n), 0, 1)
    y = (probabilities >= 0.55).astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = RandomForestClassifier(
        n_estimators=150, max_depth=6, random_state=42,
        class_weight="balanced"
    )
    model.fit(X_train, y_train)
    pred = model.predict(X_test)

    Path("model").mkdir(exist_ok=True)
    joblib.dump(model, "model/team_match_model.joblib")
    Path("dataset").mkdir(exist_ok=True)
    pd.concat([X, y.rename("suitable")], axis=1).to_csv(
        "dataset/synthetic_team_matches.csv", index=False
    )

    print("Model saved to model/team_match_model.joblib")
    print("NOTE: metrics describe agreement with synthetic rubric labels, not real team success.")
    print("Accuracy:", round(accuracy_score(y_test, pred), 3))
    print("Confusion matrix:\n", confusion_matrix(y_test, pred))
    print(classification_report(y_test, pred, zero_division=0))

if __name__ == "__main__":
    main()
