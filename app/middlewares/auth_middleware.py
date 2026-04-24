from functools import wraps
from flask import request, jsonify
from app.utils.auth_utils import decode_access_token
from app.database import execute_query

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith("Bearer "):
            return jsonify({'message': 'Missing or invalid token'}), 401

        token = auth_header.split(" ")[1]
        payload = decode_access_token(token)

        if not payload:
            return jsonify({'message': 'Token is invalid or expired'}), 401
            
        user_id = payload.get('user_id')
        device_id = payload.get('device_id')
        
        if not user_id or not device_id:
            return jsonify({'message': 'Invalid token payload'}), 401

        # Check if device is disabled
        device_query = "SELECT is_disabled FROM user_devices WHERE id = %s"
        devices = execute_query(device_query, (device_id,))
        if not devices:
            return jsonify({'message': 'Device not found'}), 401
            
        if devices[0]['is_disabled']:
            return jsonify({'message': 'Device has been disabled. Access revoked.'}), 401

        request.user_id = user_id
        request.device_id = device_id
        
        return f(*args, **kwargs)

    return decorated
