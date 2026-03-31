import json
from flask import Blueprint, render_template, request, jsonify, current_app, abort
from sqlalchemy import or_, text
from .extensions import db
from .models import Summary
from .services import (
    extract_video_id,
    get_video_info,
    get_transcript,
    summarize_with_claude,
)

main = Blueprint("main", __name__)


@main.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["PER_PAGE"]
    pagination = (
        Summary.query.order_by(Summary.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return render_template("index.html", summaries=pagination.items, pagination=pagination)


@main.route("/summarize", methods=["POST"])
def summarize():
    data = request.get_json(silent=True) or {}
    raw_url = (data.get("url") or "").strip()

    if not raw_url:
        return jsonify({"error": "URL manquante"}), 400

    video_id = extract_video_id(raw_url)
    if not video_id:
        return jsonify({"error": "URL YouTube invalide"}), 400

    # Retourne le résultat déjà calculé s'il existe.
    existing = Summary.query.filter_by(video_id=video_id).first()
    if existing:
        return jsonify({"status": "cached", "data": existing.to_dict()})

    # Récupère les métadonnées de la vidéo.
    api_key = current_app.config["YOUTUBE_API_KEY"]
    info = get_video_info(video_id, api_key)
    if not info:
        return jsonify({"error": "Vidéo introuvable ou API YouTube non configurée"}), 404

    # Récupère la transcription.
    transcript, lang = get_transcript(video_id)

    # Génère le résumé.
    anthropic_key = current_app.config["ANTHROPIC_API_KEY"]
    summary_data = summarize_with_claude(
        transcript=transcript,
        title=info["title"],
        description=info.get("description", ""),
        anthropic_api_key=anthropic_key,
        anthropic_model=current_app.config["ANTHROPIC_MODEL"],
    )
    warning = summary_data.pop("summary_warning", None)

    # Enregistre le résultat en base.
    record = Summary(
        video_id=video_id,
        title=info["title"],
        channel=info["channel"],
        thumbnail_url=info["thumbnail_url"],
        duration=info["duration"],
        view_count=info["view_count"],
        published_at=info["published_at"],
        transcript_language=lang,
        summary_fr=summary_data.get("summary_fr", ""),
        summary_en=summary_data.get("summary_en", ""),
        key_points=json.dumps(summary_data.get("key_points", []), ensure_ascii=False),
        tags=info.get("tags", ""),
    )
    db.session.add(record)
    db.session.commit()

    response = {"status": "created", "data": record.to_dict()}
    if warning:
        response["warning"] = warning
    return jsonify(response)


@main.route("/summary/<int:summary_id>")
def detail(summary_id):
    s = Summary.query.get_or_404(summary_id)
    return render_template("detail.html", summary=s)


@main.route("/summary/<int:summary_id>", methods=["DELETE"])
def delete_summary(summary_id):
    s = Summary.query.get_or_404(summary_id)
    db.session.delete(s)
    db.session.commit()
    return jsonify({"status": "deleted"})


@main.route("/api/summaries")
def api_summaries():
    summaries = Summary.query.order_by(Summary.created_at.desc()).limit(50).all()
    return jsonify([s.to_dict() for s in summaries])


@main.route("/api/summaries/search")
def api_search_summaries():
    q = request.args.get("q", "", type=str).strip()
    if not q:
        return jsonify({"error": "paramètre q manquant"}), 400

    pattern = f"%{q}%"
    results = (
        Summary.query.filter(
            or_(
                Summary.title.ilike(pattern),
                Summary.channel.ilike(pattern),
                Summary.tags.ilike(pattern),
                Summary.summary_fr.ilike(pattern),
                Summary.summary_en.ilike(pattern),
            )
        )
        .order_by(Summary.created_at.desc())
        .limit(100)
        .all()
    )
    return jsonify([s.to_dict() for s in results])


@main.route("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "db": "connected"})
    except Exception as e:
        return jsonify({"status": "error", "db": str(e)}), 500
