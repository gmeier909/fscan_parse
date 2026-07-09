from flask import Flask

from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 确保 instance 目录存在
    import os
    os.makedirs(os.path.join(app.instance_path), exist_ok=True)

    # 初始化扩展
    from fscan_parse.models import db, login_manager, migrate
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    # 自动创建数据库表（无迁移时直接建表）
    with app.app_context():
        db.create_all()

    # 注册用户加载器
    from fscan_parse.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # 注册蓝图
    from fscan_parse.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")

    from fscan_parse.projects import bp as projects_bp
    app.register_blueprint(projects_bp, url_prefix="/projects")

    from fscan_parse.admin import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # 根路由
    @app.route("/")
    def index():
        from flask import redirect, url_for
        from flask_login import current_user
        if current_user.is_authenticated:
            return redirect(url_for("projects.list_projects"))
        return redirect(url_for("auth.login"))

    # 命令行：创建管理员
    @app.cli.command("init-admin")
    def init_admin():
        """初始化管理员账户 admin / admin123"""
        from fscan_parse.models.user import User
        from werkzeug.security import generate_password_hash

        with app.app_context():
            db.create_all()
            admin = db.session.get(User, 1)
            if not admin:
                admin = User(
                    username="admin",
                    password_hash=generate_password_hash("admin123"),
                    role="admin",
                )
                db.session.add(admin)
                db.session.commit()
                print("管理员已创建: admin / admin123")
            else:
                print("管理员已存在")

    return app
