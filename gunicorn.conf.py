import os

bind = os.environ.get('GUNICORN_BIND', '0.0.0.0:8000')
workers = 2
wsgi_app = 'application.wsgi:application'
