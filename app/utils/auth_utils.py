import jwt
import datetime
import bcrypt
import hashlib
from app.config import Config

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()

def create_access_token(user_id: str, device_id: str) -> str:
    payload = {
        'user_id': user_id,
        'device_id': device_id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES),
        'iat': datetime.datetime.utcnow(),
        'has_free_trial': True ,
        'type': 'access'
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm='HS256')

def create_refresh_token(user_id: str, device_id: str) -> tuple:
    import uuid
    # Use a random UUID for the refresh token
    raw_token = str(uuid.uuid4())
    token_hash = hash_token(raw_token)
    expires_at = datetime.datetime.utcnow() + datetime.timedelta(days=Config.REFRESH_TOKEN_EXPIRE_DAYS)
    return raw_token, token_hash, expires_at

def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=['HS256'])
        if payload.get('type') != 'access':
            return None
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
