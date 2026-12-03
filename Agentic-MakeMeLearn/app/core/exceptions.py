"""Application-level exceptions.

These are deliberately independent from SQLAlchemy and framework exceptions so
that services can raise domain errors without leaking infrastructure details.
"""


class AppError(Exception):
    code = "app_error"
    status_code = 400

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(AppError):
    code = "validation_error"
    status_code = 422


class AuthenticationError(ValidationError):
    """Missing, invalid or expired credentials (HTTP 401)."""

    code = "authentication_required"
    status_code = 401


class NotFoundError(AppError):
    code = "not_found"
    status_code = 404


class ConflictError(AppError):
    code = "conflict"
    status_code = 409


class PermissionDeniedError(AppError):
    code = "permission_denied"
    status_code = 403


class VerificationError(AppError):
    """Raised when a claimed side effect cannot be verified."""

    code = "verification_failed"
    status_code = 409


class ModelUnavailableError(AppError):
    """Raised when no real provider can serve a required task."""

    code = "model_unavailable"
    status_code = 503


class ModelAnalysisError(AppError):
    """Raised when a model call fails or returns no usable content."""

    code = "model_analysis_failed"
    status_code = 502
