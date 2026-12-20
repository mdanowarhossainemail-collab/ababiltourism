#!/data/data/com.termux/files/usr/bin/bash
cd ~/ababiltourism_project
source venv/bin/activate
set -a; source .env; set +a
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
pkill -HUP gunicorn
