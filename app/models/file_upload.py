from datetime import datetime
from app import db

FILE_CATEGORIES = {
    "xray": "X-ray",
    "prescription": "Prescription",
    "lab_report": "Lab Report",
    "treatment_photo": "Treatment Photo",
    "other": "Other",
}


class FileUpload(db.Model):
    __tablename__ = "file_uploads"

    id = db.Column(db.Integer, primary_key=True)
    file_id = db.Column(db.String(20), unique=True, nullable=False)
    visit_id = db.Column(db.Integer, db.ForeignKey("visits.id"), nullable=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)

    # file_type is legacy; file_category is the new preferred field
    file_type = db.Column(db.String(20), default="other")
    file_category = db.Column(db.String(30), default="other")  # xray, prescription, lab_report, treatment_photo, other

    file_size = db.Column(db.Integer, default=0)  # bytes
    mime_type = db.Column(db.String(100))
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_deleted = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f"<FileUpload {self.original_filename}>"

    @property
    def category_display(self):
        return FILE_CATEGORIES.get(self.file_category, "Other")

    @property
    def size_display(self):
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        else:
            return f"{self.file_size / (1024 * 1024):.1f} MB"

    @property
    def is_image(self):
        return self.mime_type and self.mime_type.startswith("image/")

    @property
    def is_pdf(self):
        return self.mime_type == "application/pdf"

    @staticmethod
    def generate_file_id():
        last = FileUpload.query.order_by(FileUpload.id.desc()).first()
        num = (int(last.file_id[1:]) + 1) if last else 1
        return f"F{num:05d}"
