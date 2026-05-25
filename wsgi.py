"""
wsgi.py — WSGI entry point for production (gunicorn/uwsgi).

Usage:
    gunicorn -w 4 -b 0.0.0.0:5000 wsgi:app
    uwsgi --http 0.0.0.0:5000 --module wsgi:app --processes 4
"""
import os
import sys

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app

app = create_app(os.environ.get('FLASK_ENV', 'production'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
