from flask import Blueprint, request, jsonify, Response
import time
from app.database import execute_query
from app.utils.auth_utils import hash_password, check_password, create_access_token, create_refresh_token, hash_token
from app.middlewares.auth_middleware import token_required
import datetime

bp = Blueprint('auth', __name__)

@bp.route('/register', methods=['POST'])
def register():
    """
    Register a new user
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - username
            - password
          properties:
            username:
              type: string
            password:
              type: string
    responses:
      201:
        description: User registered successfully
      400:
        description: Bad request
    """
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'message': 'Username and password required'}), 400
        
    # Check if user exists
    existing = execute_query("SELECT id FROM users WHERE username = %s", (username,))
    if existing:
        return jsonify({'message': 'Username already exists'}), 400
        
    hashed_pw = hash_password(password)
    result = execute_query(
        "INSERT INTO users (username, password_hash) VALUES (%s, %s) RETURNING id, username", 
        (username, hashed_pw), 
        commit=True
    )
    
    return jsonify({'message': 'User registered successfully', 'user': result[0]}), 201

@bp.route('/login', methods=['POST'])
def login():
    """
    Login and register a device. Evicts previous sessions on same hardware.
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - username
            - password
          properties:
            username:
              type: string
            password:
              type: string
            device_info:
              type: string
            hardware_id:
              type: string
    responses:
      200:
        description: Login successful
      400:
        description: Bad request
      401:
        description: Invalid credentials
    """
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    device_info = data.get('device_info', 'Unknown Device')
    hardware_id = data.get('hardware_id') # New field
    
    if not username or not password:
        return jsonify({'message': 'Username and password required'}), 400
        
    users = execute_query("SELECT id, password_hash FROM users WHERE username = %s", (username,))
    if not users or not check_password(password, users[0]['password_hash']):
        return jsonify({'message': 'Invalid credentials'}), 401
        
    user_id = users[0]['id']
    
    # EVICTION LOGIC: If hardware_id is provided, disable all previous sessions on this specific hardware
    if hardware_id:
        # 1. Find all active device sessions for this hardware
        old_devices = execute_query("SELECT id FROM user_devices WHERE hardware_id = %s AND is_disabled = FALSE", (hardware_id,))
        
        if old_devices:
            old_device_ids = [d['id'] for d in old_devices]
            
            # 2. Disable these devices
            execute_query(
                "UPDATE user_devices SET is_disabled = TRUE WHERE hardware_id = %s",
                (hardware_id,),
                fetch=False,
                commit=True
            )
            
            # 3. Revoke all refresh tokens for these devices
            # This ensures even if they have a refresh token, they can't get a new access token
            execute_query(
                "UPDATE refresh_tokens SET is_revoked = TRUE WHERE device_id = ANY(%s)",
                (old_device_ids,),
                fetch=False,
                commit=True
            )
    
    # Register new device login
    device_result = execute_query(
        "INSERT INTO user_devices (user_id, device_info, hardware_id) VALUES (%s, %s, %s) RETURNING id",
        (user_id, device_info, hardware_id),
        commit=True
    )
    device_id = device_result[0]['id']
    
    # Generate tokens
    access_token = create_access_token(user_id, device_id)
    raw_refresh_token, r_token_hash, expires_at = create_refresh_token(user_id, device_id)
    
    # Store refresh token hash
    execute_query(
        "INSERT INTO refresh_tokens (token_hash, user_id, device_id, expires_at) VALUES (%s, %s, %s, %s)",
        (r_token_hash, user_id, device_id, expires_at),
        fetch=False,
        commit=True
    )
    
    return jsonify({
        'message': 'Login successful',
        'access_token': access_token,
        'refresh_token': raw_refresh_token,
        'device_id': device_id
    }), 200

@bp.route('/refresh', methods=['POST'])
def refresh():
    data = request.get_json()
    refresh_token = data.get('refresh_token')
    
    if not refresh_token:
        return jsonify({'message': 'Refresh token required'}), 400
        
    r_token_hash = hash_token(refresh_token)
    
    # Verify refresh token
    tokens = execute_query(
        "SELECT id, user_id, device_id, expires_at, is_revoked FROM refresh_tokens WHERE token_hash = %s",
        (r_token_hash,)
    )
    
    if not tokens:
        return jsonify({'message': 'Invalid refresh token'}), 401
        
    token_record = tokens[0]
    
    if token_record['is_revoked']:
        return jsonify({'message': 'Token has been revoked'}), 401
        
    # Python timestamp comparison where expires_at is timezone-aware
    if token_record['expires_at'].replace(tzinfo=None) < datetime.datetime.utcnow():
        return jsonify({'message': 'Token has expired'}), 401
        
    # Check if device is disabled
    devices = execute_query("SELECT is_disabled FROM user_devices WHERE id = %s", (token_record['device_id'],))
    if not devices or devices[0]['is_disabled']:
        return jsonify({'message': 'Device is disabled'}), 401
        
    user_id = token_record['user_id']
    device_id = token_record['device_id']
    
    # Revoke old refresh token (sliding window)
    execute_query("UPDATE refresh_tokens SET is_revoked = TRUE WHERE id = %s", (token_record['id'],), fetch=False, commit=True)
    
    # Generate new tokens
    access_token = create_access_token(user_id, device_id)
    new_raw_refresh, new_r_token_hash, expires_at = create_refresh_token(user_id, device_id)
    
    execute_query(
        "INSERT INTO refresh_tokens (token_hash, user_id, device_id, expires_at) VALUES (%s, %s, %s, %s)",
        (new_r_token_hash, user_id, device_id, expires_at),
        fetch=False,
        commit=True
    )
    
    return jsonify({
        'access_token': access_token,
        'refresh_token': new_raw_refresh
    }), 200

@bp.route('/logout', methods=['POST'])
@token_required
def logout():
    user_id = request.user_id
    device_id = request.device_id
    
    # Disable the current device and revoke all its tokens
    execute_query(
        "UPDATE user_devices SET is_disabled = TRUE WHERE id = %s AND user_id = %s",
        (device_id, user_id),
        fetch=False,
        commit=True
    )
    
    execute_query(
        "UPDATE refresh_tokens SET is_revoked = TRUE WHERE device_id = %s",
        (device_id,),
        fetch=False,
        commit=True
    )
    
    return jsonify({'message': 'Logged out successfully. Device and tokens revoked.'}), 200
