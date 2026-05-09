import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

# Test database
TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_shorten_url():
    response = client.post("/shorten", json={"original_url": "https://example.com"})
    assert response.status_code == 200
    assert "short_url" in response.json()

def test_redirect():
    # First shorten
    response = client.post("/shorten", json={"original_url": "https://example.com"})
    short_url = response.json()["short_url"]
    short_code = short_url.split("/")[-1]
    
    # Then redirect
    response = client.get(f"/{short_code}", allow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com"