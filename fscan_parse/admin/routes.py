from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash

from fscan_parse.models import db
from fscan_parse.models.user import User
from fscan_parse.models.project import Project
from fscan_parse.auth.decorators import admin_required

bp = Blueprint("admin", __name__)


@bp.route("/users")
@login_required
@admin_required
def user_list():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users)


@bp.route("/users/create", methods=["GET", "POST"])
@login_required
@admin_required
def user_create():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user")

        if not username or not password:
            flash("用户名和密码不能为空", "error")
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


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def user_edit(user_id):
    user = User.query.get_or_404(user_id)

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user")
        is_active = bool(request.form.get("is_active"))

        if not username:
            flash("用户名不能为空", "error")
            return render_template("admin/user_edit.html", user=user)

        existing = User.query.filter_by(username=username).first()
        if existing and existing.id != user.id:
            flash("用户名已存在", "error")
            return render_template("admin/user_edit.html", user=user)

        user.username = username
        user.role = role
        user.is_active = is_active

        if password:
            user.password_hash = generate_password_hash(password)

        db.session.commit()
        flash(f"用户 {username} 已更新", "success")
        return redirect(url_for("admin.user_list"))

    return render_template("admin/user_edit.html", user=user)


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def user_delete(user_id):
    if user_id == current_user.id:
        flash("不能删除自己", "error")
        return redirect(url_for("admin.user_list"))

    user = User.query.get_or_404(user_id)
    username = user.username
    db.session.delete(user)
    db.session.commit()
    flash(f"用户 {username} 已删除", "info")
    return redirect(url_for("admin.user_list"))


@bp.route("/projects")
@login_required
@admin_required
def all_projects():
    projects = Project.query.order_by(Project.updated_at.desc()).all()
    return render_template("admin/projects.html", projects=projects)
