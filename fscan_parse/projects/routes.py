import json
import hashlib

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, abort, jsonify
)
from flask_login import login_required, current_user

from fscan_parse.models import db
from fscan_parse.models.project import Project
from fscan_parse.models.upload import Upload
from fscan_parse.models.scan_result import ScanResult
from fscan_parse.parser import parse_text, parse_and_flatten

bp = Blueprint("projects", __name__)


@bp.route("/")
@login_required
def list_projects():
    if current_user.is_admin:
        projects = Project.query.order_by(Project.updated_at.desc()).all()
    else:
        projects = Project.query.filter_by(user_id=current_user.id).order_by(Project.updated_at.desc()).all()

    # 统计每个项目的结果数和上传数
    result_counts = {}
    upload_counts = {}
    for p in projects:
        result_counts[p.id] = p.scan_results.count()
        upload_counts[p.id] = p.uploads.count()

    return render_template("projects/list.html",
                           projects=projects,
                           result_counts=result_counts,
                           upload_counts=upload_counts)


@bp.route("/create", methods=["GET", "POST"])
@login_required
def create_project():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("项目名称不能为空", "error")
            return render_template("projects/create.html")

        project = Project(
            name=name,
            description=description,
            user_id=current_user.id,
        )
        db.session.add(project)
        db.session.commit()
        flash(f"项目「{name}」创建成功", "success")
        return redirect(url_for("projects.upload", project_id=project.id))

    return render_template("projects/create.html")


@bp.route("/<int:project_id>/")
@login_required
def project_detail(project_id):
    project = Project.query.get_or_404(project_id)

    # 权限检查
    if not current_user.is_admin and project.user_id != current_user.id:
        abort(403)

    # 统计
    total_results = project.scan_results.count()
    upload_count = project.uploads.count()

    # 独立主机数
    total_hosts = db.session.query(ScanResult.ip_address).filter(
        ScanResult.project_id == project_id,
        ScanResult.ip_address.isnot(None),
        ScanResult.ip_address != "",
    ).distinct().count()

    # 分类列表
    categories = db.session.query(ScanResult.category).filter(
        ScanResult.project_id == project_id
    ).distinct().all()
    categories = [c[0] for c in categories]

    return render_template("projects/detail.html",
                           project=project,
                           total_results=total_results,
                           total_hosts=total_hosts,
                           upload_count=upload_count,
                           categories=categories)


@bp.route("/<int:project_id>/upload", methods=["GET", "POST"])
@login_required
def upload(project_id):
    project = Project.query.get_or_404(project_id)

    if not current_user.is_admin and project.user_id != current_user.id:
        abort(403)

    if request.method == "POST":
        raw_texts = []

        # 文件上传
        files = request.files.getlist("files")
        for f in files:
            if f and f.filename:
                content = f.read().decode("utf-8", errors="ignore")
                raw_texts.append((f.filename, content))

        # 粘贴文本
        paste_text = request.form.get("paste_text", "").strip()
        if paste_text:
            raw_texts.append(("pasted_text.txt", paste_text))

        if not raw_texts:
            flash("请上传文件或粘贴文本", "error")
            return render_template("projects/upload.html", project=project)

        # 合并所有文本
        combined = "\n".join(text for _, text in raw_texts)
        combined_checksum = hashlib.sha256(combined.encode()).hexdigest()

        # 检查是否完全相同的组合已经上传过
        existing = Upload.query.filter_by(
            project_id=project_id, content_checksum=combined_checksum
        ).first()

        if existing:
            flash("该内容已上传过，跳过解析", "info")
            return redirect(url_for("projects.project_detail", project_id=project_id))

        # 解析
        results = parse_and_flatten(combined)

        if not results:
            flash("未识别到任何扫描结果，请检查文件格式", "warning")
        else:
            new_count = 0
            for r in results:
                # 检查 unique_key 是否已存在
                exist = ScanResult.query.filter_by(
                    project_id=project_id, unique_key=r["unique_key"]
                ).first()
                if exist:
                    continue
                sr = ScanResult(
                    project_id=project_id,
                    category=r["category"],
                    ip_address=r["ip_address"],
                    port=r["port"],
                    data_json=r["data_json"],
                    unique_key=r["unique_key"],
                )
                db.session.add(sr)
                new_count += 1

            flash(f"解析完成：新增 {new_count} 条结果（已有数据已自动跳过）", "success")

        # 保存上传记录
        upload = Upload(
            project_id=project_id,
            filename=", ".join(fn for fn, _ in raw_texts),
            raw_content=combined,
            content_checksum=combined_checksum,
        )
        db.session.add(upload)
        db.session.commit()

        return redirect(url_for("projects.project_detail", project_id=project_id))

    return render_template("projects/upload.html", project=project)


@bp.route("/<int:project_id>/delete", methods=["POST"])
@login_required
def delete_project(project_id):
    project = Project.query.get_or_404(project_id)

    if not current_user.is_admin and project.user_id != current_user.id:
        abort(403)

    name = project.name
    db.session.delete(project)
    db.session.commit()
    flash(f"项目「{name}」已删除", "info")
    return redirect(url_for("projects.list_projects"))


# ==================== View Modes ====================

@bp.route("/<int:project_id>/dashboard")
@login_required
def dashboard(project_id):
    project = Project.query.get_or_404(project_id)

    if not current_user.is_admin and project.user_id != current_user.id:
        abort(403)

    total_results = project.scan_results.count()

    # 按分类组织数据
    results = ScanResult.query.filter_by(project_id=project_id).all()
    categories = {}
    for r in results:
        if r.category not in categories:
            categories[r.category] = []
        data = json.loads(r.data_json)
        categories[r.category].append(data)

    # 分类颜色映射
    cat_colors = {}
    for cat in categories:
        if cat in ("ms17_010", "doublepulsar", "smbghost"):
            cat_colors[cat] = "card-red"
        elif "cred" in cat:
            cat_colors[cat] = "card-yellow"
        elif cat in ("web_title",):
            cat_colors[cat] = "card-green"
        elif cat in ("host_info", "net_info"):
            cat_colors[cat] = "card-blue"
        elif cat == "open_port":
            cat_colors[cat] = "card-purple"
        else:
            cat_colors[cat] = "card-blue"

    return render_template("dashboard/index.html",
                           project=project,
                           total_results=total_results,
                           categories=categories,
                           cat_colors=cat_colors)


@bp.route("/<int:project_id>/explorer")
@login_required
def explorer(project_id):
    project = Project.query.get_or_404(project_id)

    if not current_user.is_admin and project.user_id != current_user.id:
        abort(403)

    results = ScanResult.query.filter_by(project_id=project_id).all()
    categories = {}
    for r in results:
        if r.category not in categories:
            categories[r.category] = []
        data = json.loads(r.data_json)
        categories[r.category].append(data)

    category_names = list(categories.keys())

    return render_template("explorer/index.html",
                           project=project,
                           categories=categories,
                           category_names=category_names,
                           all_data_json=json.dumps(categories, ensure_ascii=False))


# ==================== AJAX API ====================

@bp.route("/<int:project_id>/api/category/<category>")
@login_required
def api_category(project_id, category):
    project = Project.query.get_or_404(project_id)

    if not current_user.is_admin and project.user_id != current_user.id:
        abort(403)

    results = ScanResult.query.filter_by(project_id=project_id, category=category).all()
    data = [json.loads(r.data_json) for r in results]
    return jsonify(data)


@bp.route("/<int:project_id>/api/summary")
@login_required
def api_summary(project_id):
    project = Project.query.get_or_404(project_id)

    if not current_user.is_admin and project.user_id != current_user.id:
        abort(403)

    results = ScanResult.query.filter_by(project_id=project_id).all()
    summary = {}
    for r in results:
        summary[r.category] = summary.get(r.category, 0) + 1
    return jsonify(summary)
