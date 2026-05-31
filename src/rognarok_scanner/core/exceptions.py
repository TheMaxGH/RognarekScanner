"""Localized exception hierarchy for scanner operations."""

from __future__ import annotations

from rognarok_scanner.localization import LocalizationManager


class ScannerError(Exception):
    """Базовая ошибка, хранящая ключ локализации для пользователя."""

    message_key = "status.error"

    def __init__(self, message_key: str | None = None, details: str | None = None) -> None:
        self.message_key = message_key or self.message_key
        self.details = details
        super().__init__(details or self.message_key)

    def localized(self, i18n: LocalizationManager) -> str:
        message = i18n.t(self.message_key)
        if self.details:
            return f"{message}: {self.details}"
        return message


class HostUnavailableError(ScannerError):
    message_key = "error.host_unavailable"


class PermissionRequiredError(ScannerError):
    message_key = "error.permission_required"


class TraceRouteError(ScannerError):
    message_key = "error.traceroute_failed"


class OperationCancelledError(ScannerError):
    message_key = "error.operation_cancelled"

