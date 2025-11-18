# wrapper created to expose `app` for gunicorn
import importlib, sys, os
sys.path.insert(0, os.path.dirname(__file__))
try:
    # try to import the original module
    from ccproject.app import app
except Exception as e:
    # fallback: create a simple Flask app that serves index
    from flask import Flask, send_from_directory
    app = Flask(__name__)
    @app.route('/')
    def _index():
        return "Wrapper fallback: original app import failed: " + str(e)