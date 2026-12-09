"""Seed Flask application. The AI coding agent extends this file."""
from flask import Flask, jsonify

app = Flask(__name__)


@app.route("/")
def index():
    return "<h1>IoT Monitoring Dashboard</h1>"


@app.route("/api/sensors")
def sensors():
    return jsonify({})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
