#!/bin/sh
set -e

echo "Waiting for database..."
while ! nc -z db 5432; do sleep 1; done
echo "Database ready."

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Checking for demo data..."
python - << 'PYEOF'
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.db import connection

with connection.cursor() as cursor:
    cursor.execute(
        "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name='accounts_customuser')"
    )
    if not cursor.fetchone()[0]:
        print("  accounts_customuser table not found – check migrations.")
        raise SystemExit(0)

from django.contrib.auth import get_user_model
User = get_user_model()

if not User.objects.exists():
    print("  Keine Benutzer gefunden – Demo-Daten werden eingespielt...")
    from django.core.management import call_command
    call_command('demo_data', verbosity=1)
    print("  ✓ Demo-Daten eingespielt.")
    print("  ✓ Login Bürger:     max.mueller  / demo1234")
    print("  ✓ Login Amtsträger: dr.fischer   / demo1234")
    print("  ✓ Login Admin:      admin        / admin1234")
else:
    print(f"  {User.objects.count()} Benutzer vorhanden – kein Seed nötig.")
PYEOF

echo "Starting application..."
exec "$@"
