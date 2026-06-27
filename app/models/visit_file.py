from datetime import datetime
from app import db
from app.models.patient_file import FILE_CATEGORIES, CATEGORY_ICONS, CATEGORY_COLORS


class VisitFile(db.Model):
    __tablename__ = "visit_files"

    id = db.Column(db.Integer, primary_key=True)
    visit_id = db.Column(db.Integer, db.ForeignKey("visits.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False, index=True)
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    file_category = db.Column(db.String(30), default="other", nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    thumbnail_path = db.Column(db.String(500), nullable=True)
    file_size = db.Column(db.Integer, default=0)   # bytes
    mime_type = db.Column(db.String(100))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    uploaded_by = db.Column(db.String(80))
    is_deleted = db.Column(db.Boolean, default=False, nullable=False)
    deleted_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    visit = db.relationship("Visit", backref=db.backref("visit_files", lazy="dynamic"))
    patient = db.relationship("Patient", backref=db.backref("visit_files", lazy="dynamic"))

    # ── Display helpers ───────────────────────────────────────────────────────

    @property
    def category_display(self):
        return FILE_CATEGORIES.get(self.file_category, "Other")

    @property
    def category_icon(self):
        return CATEGORY_ICONS.get(self.file_category, "📄")

    @property
    def category_color(self):
        return CATEGORY_COLORS.get(self.file_category, "bg-gray-100 text-gray-600")

    @property
    def is_image(self):
        return bool(self.mime_type and self.mime_type.startswith("image/"))

    @property
    def is_pdf(self):
        return self.mime_type == "application/pdf"

    @property
    def size_display(self):
        if not self.file_size:
            return "—"
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        return f"{self.file_size / (1024 * 1024):.1f} MB"

    def __repr__(self):
        return f"<VisitFile {self.original_filename}>"
