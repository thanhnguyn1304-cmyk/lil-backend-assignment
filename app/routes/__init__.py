from flask import Blueprint, jsonify, Response
import time

bp = Blueprint('main', __name__)

@bp.route('/health')
def health_check():
    return jsonify({"status": "ok"})

@bp.route('/stream-numbers')
def stream_numbers():
    def generate():
        for i in range(1, 51):
            yield f"{i}\n"
            time.sleep(3)
            print(i)
    return Response(generate(), mimetype='text/plain')
