#!/data/data/com.termux/files/usr/bin/bash
cd ~/ababiltourism_project
source venv/bin/activate
set -a; source .env; set +a
exec gunicorn ababiltourism.wsgi:application --bind 127.0.0.1:8000 --workers 2 --timeout 60
