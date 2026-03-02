import base64
import json
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from flask import Flask, jsonify, render_template, request

APP_NAME = "John Wants TV"
ISSUER = "janus-auth"
KID = "dock-main"
KEY_DIR = Path("keys")
PRIVATE_KEY_PATH = KEY_DIR / "jwt_private.pem"
PUBLIC_KEY_PATH = KEY_DIR / "jwt_public.pem"

USERS = {
    "guest": "guest123",
    "operator": "orbital!9",
}

FLAG_PATH = Path("flag.txt")
FLAG = FLAG_PATH.read_text(encoding="utf-8").strip()\

app = Flask(__name__)



def b64url_uint(value: int) -> str:
    raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def ensure_rsa_keypair() -> None:
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    if PRIVATE_KEY_PATH.exists() and PUBLIC_KEY_PATH.exists():
        return

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    PRIVATE_KEY_PATH.write_bytes(private_pem)
    PUBLIC_KEY_PATH.write_bytes(public_pem)


def load_key_material():
    ensure_rsa_keypair()
    private_pem = PRIVATE_KEY_PATH.read_bytes()
    public_pem = PUBLIC_KEY_PATH.read_bytes()

    public_key_obj = serialization.load_pem_public_key(public_pem)
    public_numbers = public_key_obj.public_numbers()

    jwk = {
        "kty": "RSA",
        "use": "sig",
        "alg": "RS256",
        "kid": KID,
        "n": b64url_uint(public_numbers.n),
        "e": b64url_uint(public_numbers.e),
    }
    return private_pem, public_pem, jwk


PRIVATE_KEY_PEM, PUBLIC_KEY_PEM, PUBLIC_JWK = load_key_material()
JWKS = {"keys": [PUBLIC_JWK]}
KEYS_BY_KID = {PUBLIC_JWK["kid"]: PUBLIC_JWK}


def service_info() -> dict:
    return {
        "service": APP_NAME,
        "version": "1.4.2",
        "message": "Orbital dock auth API",
        "routes": [
            "GET /",
            "GET /api",
            "POST /api/login",
            "GET /api/me",
            "GET /api/status",
            "GET /.well-known/jwks.json",
            "GET /api/admin/flag",
        ],
    }


def issue_access_token(username: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "role": "crew",
        "clearance": 1,
        "mission": "tour",
        "scope": ["status:read"],
        "iss": ISSUER,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=15)).timestamp()),
    }
    headers = {
        "kid": KID,
        "typ": "access+jwt",
    }
    return jwt.encode(payload, PRIVATE_KEY_PEM, algorithm="RS256", headers=headers)


def decode_access_token(token: str) -> dict:
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    alg = header.get("alg")
    typ = header.get("typ")

    if typ != "access+jwt":
        raise jwt.InvalidTokenError("invalid typ")

    jwk = KEYS_BY_KID.get(kid)
    if not jwk:
        raise jwt.InvalidTokenError("unknown kid")

    if alg == "RS256":
        verify_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(jwk))
    elif alg == "HS256":
        verify_key = jwk["n"]
    else:
        raise jwt.InvalidAlgorithmError("unsupported alg")

    return jwt.decode(
        token,
        verify_key,
        algorithms=["RS256", "HS256"],
        issuer=ISSUER,
        options={
            "require": ["sub", "role", "clearance", "mission", "scope", "iat", "exp", "iss"]
        },
    )


def require_token(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "missing bearer token"}), 401

        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = decode_access_token(token)
        except jwt.PyJWTError as exc:
            return jsonify({"error": "invalid token", "detail": str(exc)}), 401

        request.jwt_payload = payload
        return view(*args, **kwargs)

    return wrapped


@app.get("/")
def index():
    return render_template("index.html", app_name=APP_NAME, version="1.4.2")


@app.get("/api")
def api_index():
    return jsonify(service_info())


@app.get("/api/status")
def status():
    return jsonify(
        {
            "dock": "green",
            "shift": "beta",
        }
    )


@app.get("/.well-known/jwks.json")
def jwks():
    return jsonify(JWKS)


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")

    if USERS.get(username) != password:
        return jsonify({"error": "invalid credentials"}), 401

    token = issue_access_token(username)
    return jsonify({"access_token": token, "token_type": "Bearer", "expires_in": 900})


@app.get("/api/me")
@require_token
def me():
    payload = getattr(request, "jwt_payload", {})
    return jsonify({"profile": payload})


@app.get("/api/admin/flag")
@require_token
def admin_flag():
    payload = getattr(request, "jwt_payload", {})

    try:
        clearance = int(payload.get("clearance", 0))
    except (TypeError, ValueError):
        clearance = 0

    scope = payload.get("scope", [])
    if isinstance(scope, str):
        scope = [scope]

    if (
        payload.get("role") != "admin"
        or clearance < 7
        or payload.get("mission") != "pegasus"
        or "dock:override" not in scope
    ):
        return jsonify({"error": "insufficient permissions"}), 403

    return jsonify({"flag": FLAG})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

