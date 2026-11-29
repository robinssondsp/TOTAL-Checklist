#!/usr/bin/env bash
set -euo pipefail

# With a single Render instance, run migrations and seed before serving.
# No data is deleted: seed_tasks uses update_or_create on task definitions.
python manage.py migrate --noinput
python manage.py seed_tasks
exec gunicorn config.wsgi:application --bind 0.0.0.0:"${PORT:-10000}"
