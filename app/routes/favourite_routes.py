from flask import Blueprint, request, jsonify
from app.database import execute_query
from app.middlewares.auth_middleware import token_required

bp = Blueprint('favourites', __name__)

@bp.route('/', methods=['GET'])
@token_required
def get_favourites():
    user_id = request.user_id
    
    query = """
    SELECT c.id, c.name, c.description, ufc.created_at as added_at
    FROM user_favourite_classes ufc
    JOIN classes c ON ufc.class_id = c.id
    WHERE ufc.user_id = %s
    ORDER BY ufc.created_at DESC
    """
    favourites = execute_query(query, (user_id,))
    
    return jsonify({'favourites': favourites}), 200

@bp.route('/', methods=['POST'])
@token_required
def add_favourite():
    user_id = request.user_id
    data = request.get_json()
    class_id = data.get('class_id')
    
    if not class_id:
        return jsonify({'message': 'class_id is required'}), 400
        
    # Check if class exists
    classes = execute_query("SELECT id FROM classes WHERE id = %s", (class_id,))
    if not classes:
        return jsonify({'message': 'Class not found'}), 404
        
    # Check if already favourited
    existing = execute_query("SELECT * FROM user_favourite_classes WHERE user_id = %s AND class_id = %s", (user_id, class_id))
    if existing:
        return jsonify({'message': 'Class already in favourites'}), 400
        
    execute_query(
        "INSERT INTO user_favourite_classes (user_id, class_id) VALUES (%s, %s)",
        (user_id, class_id),
        fetch=False,
        commit=True
    )
    
    return jsonify({'message': 'Class added to favourites'}), 201

@bp.route('/<class_id>', methods=['DELETE'])
@token_required
def delete_favourite(class_id):
    user_id = request.user_id
        
    existing = execute_query("SELECT * FROM user_favourite_classes WHERE user_id = %s AND class_id = %s", (user_id, class_id))
    if not existing:
        return jsonify({'message': 'Class not in favourites'}), 404
        
    execute_query(
        "DELETE FROM user_favourite_classes WHERE user_id = %s AND class_id = %s",
        (user_id, class_id),
        fetch=False,
        commit=True
    )
    
    return jsonify({'message': 'Class removed from favourites'}), 200
