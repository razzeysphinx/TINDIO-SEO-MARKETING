"""Individual credentials and workspace-scoped roles."""
import hashlib
import hmac
import secrets
import sqlite3
from contextlib import closing

ROLES={"viewer":{"read"},"analyst":{"read","enqueue"},"reviewer":{"read","review"},"admin":{"read","enqueue","review","manage"}}

def digest(password,salt):
    return hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()

def provision(path,username,password,workspace,role):
    if role not in ROLES or len(password)<16 or not username or not workspace.isascii() or not workspace.replace("-","").isalnum():
        raise ValueError("Invalid account")
    salt=secrets.token_hex(16)
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,salt TEXT,hash TEXT,workspace TEXT,role TEXT)")
        db.execute("INSERT INTO users VALUES (?,?,?,?,?)",(username,salt,digest(password,salt),workspace,role))

def authenticate(path,username,password,permission):
    if len(password)>1024:
        return None
    with closing(sqlite3.connect(path)) as db:
        row=db.execute("SELECT salt,hash,workspace,role FROM users WHERE username=?",(username,)).fetchone()
    salt,expected,workspace,role=row or ("0"*32,"0"*128,"","")
    actual=digest(password,salt)
    if not hmac.compare_digest(actual,expected) or permission not in ROLES.get(role,set()):
        return None
    return workspace
