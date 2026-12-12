"""Erreurs applicatives et réponses HTTP cohérentes."""


class ApiError(Exception):
    """Erreur destinée à être renvoyée au client sous un format normalisé."""

    def __init__(self, code, message, status=400, details=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}

    def to_dict(self):
        error = {"code": self.code, "message": self.message}
        if self.details:
            error["details"] = self.details
        return {"error": error}


def validation_error(details, message="Certaines données sont invalides."):
    return ApiError("VALIDATION_ERROR", message, 422, details)


def not_found(entity="Ressource"):
    return ApiError("NOT_FOUND", f"{entity} introuvable.", 404)


def forbidden(message="Action non autorisée."):
    return ApiError("FORBIDDEN", message, 403)


def unauthorized(message="Authentification requise."):
    return ApiError("UNAUTHORIZED", message, 401)


def conflict(message, details=None):
    return ApiError("CONFLICT", message, 409, details)
