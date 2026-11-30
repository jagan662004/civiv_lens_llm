import os
import secrets
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.authentication import AuthenticationError, SimpleUser, AuthCredentials
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.authentication import AuthenticationBackend
import base64
import binascii

from groq import APIStatusError, APIConnectionError

# A pasted deployment secret can include a trailing newline.
if "GROQ_API_KEY" in os.environ:
    os.environ["GROQ_API_KEY"] = os.environ["GROQ_API_KEY"].strip()

from backend.ai_analyze import groq_client
from backend.main import app as api
from backend.database import create_table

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

def check_groq_connection():
    try:
        models = groq_client.with_options(timeout=8, max_retries=0).models.list()
        available = any(model.id == "qwen/qwen3.8-27b" for model in models.data)
        print(f"Groq connection check: reachable, configured model listed={available}", flush=True)
    except APIStatusError as error:
        print(f"Groq connection check: HTTP {error.status_code}", flush=True)
    except APIConnectionError as error:
        cause = error.__cause__
        while cause and cause.__cause__:
            cause = cause.__cause__
        print(f"Groq connection check: {type(error).__name__}, cause={type(cause).__name__}", flush=True)


@asynccontextmanager
async def lifespan(app):
    create_table()
    threading.Thread(target=check_groq_connection, daemon=True).start()
    yield

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(AuthenticationMiddleware, backend=DemoLogin(), on_error=challenge)
app.mount("/api", api)
app.mount("/", StaticFiles(directory="frontend/dist", html=True))
