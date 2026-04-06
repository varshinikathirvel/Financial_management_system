from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

def hash(admin_password: str):
    return pwd_context.hash(admin_password)

def verify(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)
