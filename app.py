from flask import Flask, session, request, render_template, redirect, flash, url_for
from flask_mail import Mail, Message
from dotenv import load_dotenv
from pymongo.errors import PyMongoError
from werkzeug.security import check_password_hash
from functools import wraps
from bson import ObjectId
from program_files.models import User
from program_files.db import db
from helpers.functions import (check_if_token_expired, psw_hash)
from helpers.classes import CreateAndSaveTokenAndExpiry

load_dotenv()

app = Flask(__name__)
app.config.from_pyfile("program_files/config.py")

mail = Mail(app)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        test = "user_id" in session
        if "user_id" in session:
            return func(*args, **kwargs)
        return redirect(url_for("login_user"))

    return wrapper


def required_role_admin(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        col = db.get_collection("user")
        user = col.find_one({"_id": ObjectId(session["user_id"])})
        if user["role"] == "admin":
            return func(*args, **kwargs)
        else:
            flash("Endast admin kan besöka den sida du försökte nå.")
            return redirect(url_for("index"))

    return wrapper


@app.route('/')
def index():
    return 'Hello World!'


@app.route('/member_dashboard/')
@login_required
def member_dashboard():
    print("user_id" in session)
    return render_template("member_dashboard.html")


@app.route('/register_user/', methods=("GET", "POST"))
@login_required
@required_role_admin
def register_user():
    if request.method == "POST":
        fname = request.form["fname"]
        lname = request.form["lname"]
        email = request.form["email"]
        role = request.form["role"]

        if all([fname, lname, email, role]):
            try:
                new_user = User(fname, lname, email, role)
                new_user_dict = new_user.to_dict()
                col = db.get_collection("user")
                col.insert_one(new_user_dict)
                flash(
                    f"Användaren skapades. Användarnamn: {new_user_dict["username"]}. "
                    f"Lösenord: {new_user.psw}",
                )

            except ValueError as e:
                flash(str(e))

            except PyMongoError as e:
                flash(str(e))

        else:
            flash("Fyll i alla fält.")

    return render_template("register_user.html")


@app.route('/login_user/', methods=("GET", "POST"))
def login_user():
    if request.method == "POST":
        username = request.form["username"]
        psw = request.form["psw"]

        if all([username, psw]):
            col = db.get_collection("user")
            user = col.find_one({"username": username})

            if user:
                match check_password_hash(user["hashed"], psw):
                    case True:
                        session['user_id'] = str(user['_id'])
                        return redirect(url_for("member_dashboard"))
                    case False:
                        flash("Fel lösenord.")
            else:
                flash("Användaren hittades inte.")

        else:
            flash("Fyll i alla fält.")

    return render_template("login_user.html")


@app.route('/logout_user/', methods=['POST'])
@login_required
def logout_user():
    session.clear()
    flash("Du är utloggad.")
    return redirect(url_for('login_user'))


@app.route('/psw_reset_link/', methods=["GET", "POST"])
@login_required
def psw_reset_link():
    if request.method == "POST":
        username = request.form["username"]

        if username:
            try:
                token, user = CreateAndSaveTokenAndExpiry(db, username).run()
                reset_url = url_for("reset_psw", token=token, _external=True)
                msg = Message("Länk", recipients=[user["email"]], body=reset_url)
                mail.send(msg)
                flash(f"Vi har skickat ett mail till {user['email']} med en länk.")

            except LookupError:
                flash("Användaren hittades inte.")

        else:
            flash("Fyll i alla fält.")

    return render_template("psw_reset_link.html")


@app.route('/reset_psw/<token>', methods=["GET", "POST"])
def reset_psw(token):
    col = db.get_collection("user")
    user = col.find_one({"token": token})

    if not user:
        flash("Ogiltig återställningslänk.")
        return redirect(url_for("psw_reset_link"))

    if check_if_token_expired(user["token_expiry"]):
        flash("Återställningslänken har gått ut.")
        return redirect(url_for("psw_reset_link"))

    if request.method == "POST":
        password = request.form["password"]
        hashed = psw_hash(password)
        query_filter = {"username": user["username"]}
        op = {"$set": {"hashed": hashed}, "$unset": {"token": "", "token_expiry": ""}}
        col.update_one(query_filter, op)
        flash("Ditt lösenord har ändrats.")
        return redirect(url_for("login_user"))

    return render_template("reset_psw.html")


@app.route('/delete_user/', methods=["GET", "POST"])
@login_required
@required_role_admin
def delete_user():
    col = db.get_collection("user")
    all_users = col.find({})
    all_users = [(user["fname"], user["lname"], user["username"]) for user in all_users]

    if request.method == "POST":
        username = request.form.get("username")

        if username:
            user = col.find_one({"username": username})

            if not user:
                flash("Användaren hittades inte.")
                return render_template("delete_user.html", all_users=all_users)

            query_filter = {"username": username}

            try:
                result = col.delete_one(query_filter)
                match result.deleted_count:
                    case 1:
                        flash(f"Användaren {username} är nu borttagen från databasen.")
                    case 0:
                        flash("Operationen misslyckades.")

            except PyMongoError as e:
                flash(str(e))

        else:
            flash("Fyll i alla fält.")

    return render_template("delete_user.html", all_users=all_users)


@app.route('/update_role/', methods=["GET", "POST"])
@login_required
@required_role_admin
def update_role():
    col = db.get_collection("user")
    all_users = col.find({})
    all_users = [(user["fname"], user["lname"], user["username"]) for user in all_users]

    if request.method == "POST":
        username = request.form.get("username")
        role = request.form.get("role")

        if all([username, role]):
            user = col.find_one({"username": username})

            if not user:
                flash("Användaren hittades inte.")
                return render_template("update_role.html", all_users=all_users)

            query_filter = {'username': username}
            update_operation = {'$set': {'role': role}}

            try:
                result = col.update_one(query_filter, update_operation)
                match result.modified_count:
                    case 1:
                        flash(f"Rollen ändrades till {role}.")

                    case 0:
                        flash("Inga ändringar gjordes.")

            except PyMongoError as e:
                flash(str(e))

        else:
            flash("Fyll i alla fält.")

    return render_template("update_role.html", all_users=all_users)


if __name__ == '__main__':
    app.run()
