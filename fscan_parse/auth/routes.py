from flask import Blueprint, jsonify, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from fscan_parse.models import db
from fscan_parse.models.user import User
from fscan_parse.auth.decorators import admin_required

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("projects.list_projects"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            if not user.is_active:
                flash("账户已被禁用，请联系管理员", "error")
                return render_template("auth/login.html")

            login_user(user, remember=request.form.get("remember"))
            next_page = request.args.get("next")
            flash(f"欢迎回来，{user.username}！", "success")
            return redirect(next_page or url_for("projects.list_projects"))

        flash("用户名或密码错误", "error")

    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("已安全退出", "info")
    return redirect(url_for("auth.login"))


@bp.route("/register", methods=["GET", "POST"])
@login_required
@admin_required
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user")

        if not username or not password:
            flash("用户名和密码不能为空", "error")
            return render_template("auth/register.html")

        if len(username) < 3:
            flash("用户名至少3个字符", "error")
            return render_template("auth/register.html")

        if len(password) < 6:
            flash("密码至少6个字符", "error")
            return render_template("auth/register.html")

        if User.query.filter_by(username=username).first():
            flash("用户名已存在", "error")
            return render_template("auth/register.html")

        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            role=role,
        )
        db.session.add(user)
        db.session.commit()
        flash(f"用户 {username} 创建成功", "success")
        return redirect(url_for("admin.user_list"))

    return render_template("auth/register.html")
