from werkzeug.security import generate_password_hash
from datetime import datetime


def psw_hash(password):
    return generate_password_hash(password, method='scrypt', salt_length=16)


def check_if_token_expired(expiry):
    if expiry < datetime.now():
        return True
    return False
