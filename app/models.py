from datetime import datetime
from .extensions import db


class Summary(db.Model):
    __tablename__ = "summaries"

    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    title = db.Column(db.String(500), nullable=False)
    channel = db.Column(db.String(200))
    thumbnail_url = db.Column(db.String(500))
    duration = db.Column(db.String(20))
    view_count = db.Column(db.BigInteger, default=0)
    published_at = db.Column(db.String(50))
    transcript_language = db.Column(db.String(10))
    summary_fr = db.Column(db.Text)
    summary_en = db.Column(db.Text)
    key_points = db.Column(db.Text)   # JSON string
    tags = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        import json
        return {
            "id": self.id,
            "video_id": self.video_id,
            "title": self.title,
            "channel": self.channel,
            "thumbnail_url": self.thumbnail_url,
            "duration": self.duration,
            "view_count": self.view_count,
            "published_at": self.published_at,
            "transcript_language": self.transcript_language,
            "summary_fr": self.summary_fr,
            "summary_en": self.summary_en,
            "key_points": json.loads(self.key_points) if self.key_points else [],
            "tags": self.tags,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
