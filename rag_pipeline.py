import chromadb
from sentence_transformers import SentenceTransformer
import requests
from datetime import datetime
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
API_KEY = os.getenv("NEWS_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

model = SentenceTransformer("all-MiniLM-L6-v2")
client_llm = OpenAI(api_key=OPENAI_API_KEY)

client = chromadb.Client()
collection = client.create_collection(name="news_collection")

def fetch_news(query="technology"):
    url = f"https://newsapi.org/v2/everything?q={query}&apiKey={API_KEY}"
    response = requests.get(url)
    articles = response.json().get("articles", [])
    news_list = []
    for i, article in enumerate(articles):
        news_list.append({
            "id": str(i),
            "title": article["title"],
            "content": article.get("description", ""),
            "url": article["url"],
            "publishedAt": article["publishedAt"]
        })
    return news_list

def store_news(news_list):
    for article in news_list:
        text = article["title"] + " " + article["content"]
        embedding = model.encode(text).tolist()
        collection.add(
            ids=[article["id"]],
            embeddings=[embedding],
            documents=[text],
            metadatas=[{
                "title": article["title"],
                "url": article["url"],
                "date": article["publishedAt"]
            }]
        )

def expand_query(query):
    expansions = {
        "AI": "artificial intelligence machine learning deep learning",
        "healthcare": "medical hospital biotech health tech"
    }
    expanded = query
    for key, value in expansions.items():
        if key.lower() in query.lower():
            expanded += " " + value
    return expanded

def retrieve_articles(query):
    expanded_query = expand_query(query)
    query_embedding = model.encode(expanded_query).tolist()
    results = collection.query(query_embeddings=[query_embedding], n_results=5)
    return results

def rerank_results(results):
    docs = results["metadatas"][0]
    sorted_docs = sorted(
        docs,
        key=lambda x: datetime.strptime(x["date"], "%Y-%m-%dT%H:%M:%SZ"),
        reverse=True
    )
    return sorted_docs

def summarize_article(text):
    if not OPENAI_API_KEY:
        return text
    prompt = f"Summarize in 2 lines: {text}"
    response = client_llm.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content

def generate_feed(query):
    results = retrieve_articles(query)
    ranked = rerank_results(results)
    feed = []
    for item in ranked:
        summary = summarize_article(item["title"])
        feed.append({
            "title": item["title"],
            "url": item["url"],
            "summary": summary
        })
    return feed
