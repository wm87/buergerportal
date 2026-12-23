"""Strukturierte Protokollierung mit durchgängiger Request-ID."""

import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

request_id_var: ContextVar[str] = ContextVar('request_id', default='-')


class RequestIdFilter(logging.Filter):
    """Ergänzt jeden Eintrag um die ID der laufenden Anfrage."""

    def filter(self, record: logging.LogRecord) -> bool:
        # Django protokolliert 4xx-Antworten erst nach der Middleware; dann hilft nur die Anfrage.
        anfrage = getattr(record, 'request', None)
        record.request_id = getattr(anfrage, 'request_id', None) or request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    """Eine JSON-Zeile je Eintrag, damit Logsysteme ohne Sonderregeln einlesen können."""

    def format(self, record: logging.LogRecord) -> str:
        eintrag: dict[str, Any] = {
            'zeit': datetime.fromtimestamp(record.created, UTC).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'nachricht': record.getMessage(),
            'request_id': getattr(record, 'request_id', '-'),
        }
        status = getattr(record, 'status_code', None)
        if status is not None:
            eintrag['status'] = status
        if record.exc_info:
            eintrag['fehler'] = self.formatException(record.exc_info)
        return json.dumps(eintrag, ensure_ascii=False)
