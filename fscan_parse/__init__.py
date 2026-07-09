from flask import Flask

from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    import os
    os.makedirs(os.path.join(app.instance_path), exist_ok=True)

    # 1. 初始化扩展
    from fscan_parse.models import db, login_manager, migrate
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    # 2. 导入所有模型（必须在 create_all 之前）
    from fscan_parse.models.user import User
    from fscan_parse.models.project import Project
    from fscan_parse.models.upload import Upload
    from fscan_parse.models.scan_result import ScanResult

    # 3. 自动建表 + 创建默认管理员
    with app.app_context():
        db.create_all()
        _ensure_admin(app)

    # 4. 用户加载器（旧cookie指向不存在的用户时返回None，触发重新登录）
    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except Exception:
            return None

    # 5. 注册蓝图
    from fscan_parse.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")

    from fscan_parse.projects import bp as projects_bp
    app.register_blueprint(projects_bp, url_prefix="/projects")

    from fscan_parse.admin import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # 6. 根路由
    @app.route("/")
    def index():
        from flask import redirect, url_for
        from flask_login import current_user
        if current_user.is_authenticated:
            return redirect(url_for("projects.list_projects"))
        return redirect(url_for("auth.login"))

    return app


def _ensure_admin(app):
    """首次启动自动创建管理员 admin / admin123"""
    from fscan_parse.models.user import User
    from werkzeug.security import generate_password_hash

    if User.query.filter_by(username="admin").first():
        return
    admin = User(
        username="admin",
        password_hash=generate_password_hash("admin123"),
        role="admin",
    )
    from fscan_parse.models import db
    db.session.add(admin)
    db.session.commit()
