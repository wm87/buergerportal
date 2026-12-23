"""Gunicorn-Konfiguration; wird aus dem Arbeitsverzeichnis automatisch geladen."""

import os

bind = '0.0.0.0:8000'
worker_class = 'gthread'
workers = int(os.environ.get('WEB_WORKERS', '2'))
threads = int(os.environ.get('WEB_THREADS', '4'))
timeout = 30
graceful_timeout = 30
keepalive = 5
# Regelmäßiger, zeitlich gestreuter Neustart begrenzt schleichenden Speicherverbrauch.
max_requests = 1000
max_requests_jitter = 100
worker_tmp_dir = '/dev/shm'  # noqa: S108
control_socket_disable = True
accesslog = '-'
access_log_format = (
    '{"zeit":"%(t)s","logger":"zugriff","methode":"%(m)s","pfad":"%(U)s","status":%(s)s,'
    '"bytes":"%(B)s","dauer_us":%(D)s,"request_id":"%({x-request-id}o)s"}'
)
