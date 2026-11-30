import os
import secrets

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.authentication import AuthenticationError, SimpleUser, AuthCredentials
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.authentication import AuthenticationBackend
import base64
import binascii

from backend.main import app as api

password = os.environ["DEMO_PASSWORD"]
if len(password) < 16:
    raise RuntimeError("Set a demo password of at least 16 characters")

class DemoLogin(AuthenticationBackend):
    async def authenticate(self, conn):
        scheme, _, encoded = conn.headers.get("Authorization", "").partition(" ")
        if scheme.lower() == "basic":
            try:
                supplied = base64.b64decode(encoded, validate=True)
            except (ValueError, binascii.Error):
                supplied = b""
            if secrets.compare_digest(supplied, ("demo:" + password).encode()):
                return AuthCredentials(["authenticated"]), SimpleUser("demo")
        raise AuthenticationError()

def challenge(conn, exc):
    return PlainTextResponse("Demo sign-in required", status_code=401,
                             headers={"WWW-Authenticate": 'Basic realm="Civic demo"'})

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(AuthenticationMiddleware, backend=DemoLogin(), on_error=challenge)
from backend.database import create_table
app.add_event_handler("startup", create_table)
app.mount("/api", api)
app.mount("/", StaticFiles(directory="frontend/dist", html=True))
