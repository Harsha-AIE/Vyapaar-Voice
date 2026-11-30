from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import get_settings
from .db import init_db
from .routers import auth, data, inventory, onboarding, reminders, system, voice

@asynccontextmanager
async def lifespan(_):
    init_db(); yield

app = FastAPI(title="VyaparVoice API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_methods=["*"], allow_headers=["*"])
for r in (system, auth, data, inventory, reminders, voice, onboarding):
    app.include_router(r.router, prefix="/api/v1")
