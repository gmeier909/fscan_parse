from . import db


class Upload(db.Model):
    __tablename__ = "uploads"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    filename = db.Column(db.String(256), nullable=False)
    raw_content = db.Column(db.Text, nullable=False)
    content_checksum = db.Column(db.String(64), nullable=False, index=True)
    uploaded_at = db.Column(db.DateTime, default=db.func.now())

    def __repr__(self):
        return f"<Upload {self.filename}>"
