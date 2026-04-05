from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from rag_pipeline import fetch_news, store_news, generate_feed
from database import SessionLocal, User, History
from passlib.hash import bcrypt

app = FastAPI()
db = SessionLocal()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

news = fetch_news("technology")
store_news(news)

@app.get("/")
def home():
    return {"message": "RAG News API Running"}

@app.post("/register")
def register(username: str, password: str):
    hashed = bcrypt.hash(password)
    user = User(username=username, password=hashed)
    db.add(user)
    db.commit()
    return {"message": "User created"}

@app.post("/login")
def login(username: str, password: str):
    user = db.query(User).filter(User.username == username).first()
    if user and bcrypt.verify(password, user.password):
        return {"message": "Login successful"}
    return {"error": "Invalid credentials"}

def save_history(username, query):
    entry = History(username=username, query=query)
    db.add(entry)
    db.commit()

@app.get("/news")
def get_news(query: str, username: str):
    save_history(username, query)
    feed = generate_feed(query)
    return {"personalized_news": feed}
