from flask import Flask, request, jsonify
from flask_jwt_extended import *
from models import db, User, ScriptRun
import subprocess

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///db.sqlite3"
app.config["JWT_SECRET_KEY"] = "super-secret"

db.init_app(app)
jwt = JWTManager(app)

with app.app_context():
    db.create_all()

# 🔐 Login
@app.route("/login", methods=["POST"])
def login():
    data = request.json
    user = User.query.filter_by(username=data["username"]).first()

    if user and user.password == data["password"]:
        token = create_access_token(identity={
            "id": user.id,
            "username": user.username,
            "role": user.role
        })
        return jsonify(access_token=token)

    return jsonify({"msg": "Bad credentials"}), 401


# ▶️ Run script
@app.route("/run-script", methods=["POST"])
@jwt_required()
def run_script():
    user = get_jwt_identity()

    result = subprocess.run(
        ["./script.sh"],
        capture_output=True,
        text=True
    )

    run = ScriptRun(
        user_id=user["id"],
        status="SUCCESS" if result.returncode == 0 else "ERROR",
        output=result.stdout,
        error=result.stderr
    )

    db.session.add(run)
    db.session.commit()

    return jsonify({
        "output": result.stdout,
        "error": result.stderr
    })


# 👑 ADMIN: voir les runs
@app.route("/admin/runs", methods=["GET"])
@jwt_required()
def get_runs():
    user = get_jwt_identity()

    if user["role"] != "ADMIN":
        return jsonify({"msg": "Forbidden"}), 403

    runs = ScriptRun.query.all()

    data = []
    for r in runs:
        data.append({
            "id": r.id,
            "user_id": r.user_id,
            "status": r.status,
            "output": r.output,
            "date": r.created_at
        })

    return jsonify(data)


# 👑 ADMIN: créer user
@app.route("/admin/create-user", methods=["POST"])
@jwt_required()
def create_user():
    user = get_jwt_identity()

    if user["role"] != "ADMIN":
        return jsonify({"msg": "Forbidden"}), 403

    data = request.json

    new_user = User(
        username=data["username"],
        password=data["password"],
        role=data.get("role", "USER")
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({"msg": "User created"})


if __name__ == "__main__":
    app.run(debug=True)