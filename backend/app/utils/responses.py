"""Réponses JSON et pagination."""
from flask import jsonify, request


def ok(data, status=200):
    return jsonify(data), status


def created(data):
    return jsonify(data), 201


def no_content():
    return "", 204


def paginated(items, page, per_page, total, extra=None):
    payload = {
        "data": items,
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": (total + per_page - 1) // per_page if per_page else 0,
        },
    }
    if extra:
        payload.update(extra)
    return jsonify(payload)


def pagination_args(default_per_page=20, max_per_page=100):
    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page
    per_page = max(1, min(per_page, max_per_page))
    return page, per_page
