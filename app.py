import os
from functools import wraps
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Team, Membership, JoinRequest
from matching import recommend, split_items

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///teammatch.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to continue."

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def organizer_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != "organizer":
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_globals():
    return {"site_name": "TeamMatch"}

@app.route("/")
def index():
    teams = Team.query.order_by(Team.created_at.desc()).limit(6).all()
    return render_template("index.html", teams=teams)

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email, and a password of at least 8 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("This email is already registered.", "warning")
        else:
            user = User(name=name, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome! Complete your profile to get team recommendations.", "success")
            return redirect(url_for("profile"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("organizer") if user.role == "organizer" else url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    memberships = Membership.query.filter_by(user_id=current_user.id).all()
    requests = JoinRequest.query.filter_by(user_id=current_user.id).order_by(JoinRequest.created_at.desc()).all()
    teams = Team.query.all()
    suggestions = recommend(current_user, teams)
    return render_template("dashboard.html", memberships=memberships, requests=requests, suggestions=suggestions)

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.name = request.form.get("name", "").strip()
        current_user.skills = request.form.get("skills", "").strip()
        current_user.interests = request.form.get("interests", "").strip()
        current_user.bio = request.form.get("bio", "").strip()
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("dashboard"))
    return render_template("profile.html")

@app.route("/teams")
def teams():
    all_teams = Team.query.order_by(Team.created_at.desc()).all()
    return render_template("teams.html", teams=all_teams)

@app.route("/teams/create", methods=["GET", "POST"])
@login_required
def create_team():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Team name is required.", "danger")
            return render_template("create_team.html")
        team = Team(
            name=name,
            project_idea=request.form.get("project_idea", "").strip(),
            required_skills=request.form.get("required_skills", "").strip(),
            max_members=max(2, min(8, int(request.form.get("max_members", 4)))),
            created_by_id=current_user.id
        )
        db.session.add(team)
        db.session.flush()
        db.session.add(Membership(team_id=team.id, user_id=current_user.id))
        db.session.commit()
        flash("Your team has been created.", "success")
        return redirect(url_for("teams"))
    return render_template("create_team.html")

@app.route("/teams/<int:team_id>/request", methods=["POST"])
@login_required
def request_join(team_id):
    team = db.session.get(Team, team_id) or abort(404)
    if team.spots_left < 1:
        flash("This team is full.", "warning")
    elif Membership.query.filter_by(team_id=team.id, user_id=current_user.id).first():
        flash("You are already a member of this team.", "info")
    elif JoinRequest.query.filter_by(team_id=team.id, user_id=current_user.id).first():
        flash("You already sent a request to this team.", "info")
    else:
        db.session.add(JoinRequest(team_id=team.id, user_id=current_user.id))
        db.session.commit()
        flash("Join request sent.", "success")
    return redirect(request.referrer or url_for("teams"))

@app.route("/requests/<int:request_id>/<action>", methods=["POST"])
@login_required
def handle_request(request_id, action):
    join_request = db.session.get(JoinRequest, request_id) or abort(404)
    team = join_request.team
    if current_user.id != team.created_by_id and current_user.role != "organizer":
        abort(403)
    if action not in ("accept", "reject") or join_request.status != "pending":
        abort(400)
    if action == "accept" and team.spots_left > 0:
        db.session.add(Membership(team_id=team.id, user_id=join_request.user_id))
        join_request.status = "accepted"
        flash("Participant added to the team.", "success")
    else:
        join_request.status = "rejected"
        flash("Request rejected or team is full.", "info")
    db.session.commit()
    return redirect(request.referrer or url_for("dashboard"))

@app.route("/organizer")
@organizer_required
def organizer():
    users = User.query.filter_by(role="participant").order_by(User.created_at.desc()).all()
    all_teams = Team.query.order_by(Team.created_at.desc()).all()
    pending = JoinRequest.query.filter_by(status="pending").order_by(JoinRequest.created_at.desc()).all()
    return render_template("organizer.html", users=users, teams=all_teams, pending=pending,
        pending_count=len(pending), participant_count=len(users), team_count=len(all_teams))

@app.route("/organizer/users/<int:user_id>/<action>", methods=["POST"])
@organizer_required
def review_user(user_id, action):
    user = db.session.get(User, user_id) or abort(404)
    if action not in ("accept", "decline"):
        abort(400)
    # MVP registration review: accepted participants can use team features.
    user.bio = (user.bio or "").replace("[PENDING]", "").strip()
    if action == "decline":
        user.bio = "[DECLINED] " + user.bio
    db.session.commit()
    flash(f"{user.name}'s registration marked {action}ed.", "success")
    return redirect(url_for("organizer"))

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The page or item could not be found."), 404

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")