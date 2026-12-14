
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import os

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "development-only-change-this"
)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///interview.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# DATABASE MODELS

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Interview(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    role = db.Column(db.String(100))
    question = db.Column(db.Text)
    answer = db.Column(db.Text)
    score = db.Column(db.Integer)
    feedback = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# SAMPLE QUESTIONS

QUESTIONS = {
    "Python Developer": [
        {
            "question": "What is Python?",
            "keywords": ["programming", "language", "interpreted"]
        },
        {
            "question": "What is OOP in Python?",
            "keywords": ["class", "object", "inheritance", "encapsulation"]
        },
        {
            "question": "What is a Python list?",
            "keywords": ["mutable", "elements", "collection"]
        }
    ],
    "Java Developer": [
        {
            "question": "What is Java?",
            "keywords": ["object", "oriented", "programming", "platform"]
        },
        {
            "question": "What is inheritance?",
            "keywords": ["class", "parent", "child", "reuse"]
        }
    ],
    "Data Analyst": [
        {
            "question": "What is data cleaning?",
            "keywords": ["missing", "duplicate", "incorrect", "data"]
        },
        {
            "question": "Explain mean, median and mode.",
            "keywords": ["average", "middle", "frequency"]
        }
    ]
}


# LOGIN PROTECTION

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# HOME PAGE

@app.route("/")
def home():
    return render_template("index.html")


# REGISTER

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please complete all fields.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "error")
            return redirect(url_for("register"))

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session["user_id"] = user.id
            session["user_name"] = user.name
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# LOGOUT

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# DASHBOARD

@app.route("/dashboard")
@login_required
def dashboard():
    interviews = Interview.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Interview.created_at.desc()).all()

    total = len(interviews)
    average = (
        round(sum(i.score for i in interviews) / total)
        if total else 0
    )

    return render_template(
        "dashboard.html",
        interviews=interviews,
        total=total,
        average=average
    )


# START INTERVIEW

@app.route("/interview", methods=["GET", "POST"])
@login_required
def interview():
    if request.method == "POST":
        role = request.form.get("role")

        if role not in QUESTIONS:
            flash("Please select a valid role.", "error")
            return redirect(url_for("interview"))

        session["role"] = role
        session["question_index"] = 0
        return redirect(url_for("practice"))

    return render_template(
        "interview.html",
        roles=list(QUESTIONS.keys())
    )


# PRACTICE QUESTIONS

@app.route("/practice", methods=["GET", "POST"])
@login_required
def practice():
    role = session.get("role")

    if role not in QUESTIONS:
        return redirect(url_for("interview"))

    index = session.get("question_index", 0)
    questions = QUESTIONS[role]

    if request.method == "POST":
        answer = request.form.get("answer", "").strip()

        if not answer:
            flash("Please enter your answer.", "error")
            return redirect(url_for("practice"))

        question = questions[index]

        score, feedback = evaluate_answer(
            answer, question["keywords"]
        )

        record = Interview(
            user_id=session["user_id"],
            role=role,
            question=question["question"],
            answer=answer,
            score=score,
            feedback=feedback
        )

        db.session.add(record)
        db.session.commit()

        session["question_index"] = index + 1

        if index + 1 >= len(questions):
            session.pop("role", None)
            session.pop("question_index", None)
            flash("Interview practice completed!", "success")
            return redirect(url_for("dashboard"))

        return redirect(url_for("practice"))

    return render_template(
        "practice.html",
        question=questions[index]["question"],
        number=index + 1,
        total=len(questions)
    )


# BASIC ANSWER EVALUATION

def evaluate_answer(answer, keywords):
    answer_lower = answer.lower()

    matched = [
        word for word in keywords
        if word.lower() in answer_lower
    ]

    score = round((len(matched) / len(keywords)) * 100)

    if score >= 75:
        feedback = "Good answer! You included most important concepts."
    elif score >= 40:
        feedback = "Good attempt. Add more technical concepts."
    else:
        feedback = "Keep practicing. Your answer needs more detail."

    return score, feedback


# RESULTS

@app.route("/results")
@login_required
def results():
    interviews = Interview.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Interview.created_at.desc()).all()

    return render_template("results.html", interviews=interviews)


# DATABASE INITIALIZATION

with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
