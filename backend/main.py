from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
import models

# Since we define the models in models.py, we make sure they are included when init_db creates tables
# Note: database.py already imports DocumentChunk, but we also want the User/Chat models to be created.
from database import engine

from routes import auth, admin, chat, quiz

app = FastAPI(title="Shala Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict to frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(chat.router)
app.include_router(quiz.router)

@app.on_event("startup")
def on_startup():
    # Make sure all models are created in the database (including vector extension)
    init_db()
    print("FastAPI startup: Database initialized.")

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "shala-backend"}
