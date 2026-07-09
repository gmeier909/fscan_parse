from . import db


class ScanResult(db.Model):
    __tablename__ = "scan_results"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    category = db.Column(db.String(32), nullable=False, index=True)
    ip_address = db.Column(db.String(45), nullable=True, index=True)
    port = db.Column(db.Integer, nullable=True)
    data_json = db.Column(db.Text, nullable=False)
    unique_key = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())

    __table_args__ = (
        db.UniqueConstraint("project_id", "unique_key", name="uq_project_unique_key"),
    )

    def __repr__(self):
        return f"<ScanResult {self.category} {self.ip_address}>"
