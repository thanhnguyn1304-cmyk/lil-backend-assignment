from flask import Blueprint, request, jsonify
from app.database import execute_query
from app.middlewares.auth_middleware import token_required

bp = Blueprint('devices', __name__)

@bp.route('/', methods=['GET'])
@token_required
def get_devices():
    user_id = request.user_id
    devices = execute_query(
        "SELECT id, device_info, is_disabled, created_at FROM user_devices WHERE user_id = %s ORDER BY created_at DESC",
        (user_id,)
    )
    return jsonify({'devices': devices}), 200

@bp.route('/<device_id>', methods=['PATCH'])
@token_required
def patch_device(device_id):
    user_id = request.user_id
    data = request.get_json()
    is_disabled = data.get('is_disabled', True)
    
    # Check if the device belongs to the user
    devices = execute_query("SELECT id FROM user_devices WHERE id = %s AND user_id = %s", (device_id, user_id))
    if not devices:
        return jsonify({'message': 'Device not found'}), 404
        
    execute_query(
        "UPDATE user_devices SET is_disabled = %s WHERE id = %s",
        (is_disabled, device_id),
        fetch=False,
        commit=True
    )
    
    if is_disabled:
        # Revoke tokens associated with this device
        execute_query(
            "UPDATE refresh_tokens SET is_revoked = TRUE WHERE device_id = %s",
            (device_id,),
            fetch=False,
            commit=True
        )
        
    return jsonify({'message': 'Device status updated successfully'}), 200

@bp.route('/<device_id>', methods=['DELETE'])
@token_required
def delete_device(device_id):
    user_id = request.user_id
    # Instead of hard delete, disable + revoke as user requested
    devices = execute_query("SELECT id FROM user_devices WHERE id = %s AND user_id = %s", (device_id, user_id))
    if not devices:
        return jsonify({'message': 'Device not found'}), 404
        
    execute_query(
        "UPDATE user_devices SET is_disabled = TRUE WHERE id = %s",
        (device_id,),
        fetch=False,
        commit=True
    )
    
    execute_query(
        "UPDATE refresh_tokens SET is_revoked = TRUE WHERE device_id = %s",
        (device_id,),
        fetch=False,
        commit=True
    )
    
    return jsonify({'message': 'Device disabled and tokens revoked'}), 200
