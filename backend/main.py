
import secrets
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from backend.agent import run_agent
from sqlalchemy.orm import Session
from backend.commerce import router as commerce_router
from backend.database import engine, Base, SessionLocal
from backend import models
from backend.schemas import EvalTokenRequest

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Twiggy Genie API")
app.add_middleware(
    CORSMiddleware,
allow_origins=[
    "http://localhost:5173",
    "https://*.vercel.app",
],
allow_origin_regex=r"https://.*\.vercel\.app",    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
class ChatRequest(BaseModel):
    message: str
    token: str

@app.post("/api/chat")
async def chat(data: ChatRequest):
    answer = await run_agent(data.message, data.token)
    return {"answer": answer}

app.include_router(commerce_router)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def home():
    return {"message": "Twiggy Genie API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/eval/token")
def create_eval_token(
    data: EvalTokenRequest,
    db: Session = Depends(get_db)
):
    token = secrets.token_urlsafe(32)

    user = models.User(
        city=data.city,
        diet=data.diet,
        allergens=data.allergens,
        budget=data.budget,
        api_token=token
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {"token": token}
