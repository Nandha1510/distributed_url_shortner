from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
import redis
import os
from .database import get_db
from .models import URL
from .utils import generate_short_code, is_valid_url
from .routes import analytics
import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("app.log")
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Distributed URL Shortener", version="1.0.0")

# Redis client
redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))

# Rate limiting
RATE_LIMIT = 10
WINDOW = 60

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path in ["/docs", "/redoc", "/openapi.json"]:
        return await call_next(request)
    
    client_ip = request.client.host
    key = f"rate_limit:{client_ip}"
    
    current = redis_client.get(key)
    if current:
        current = int(current)
        if current >= RATE_LIMIT:
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
        redis_client.incr(key)
    else:
        redis_client.setex(key, WINDOW, 1)
    
    response = await call_next(request)
    return response

app.include_router(analytics.router, prefix="/analytics", tags=["analytics"])

@app.post("/shorten")
async def shorten_url(original_url: str, db: Session = Depends(get_db)):
    logger.info(f"Shortening URL: {original_url}")
    if not is_valid_url(original_url):
        logger.warning(f"Invalid URL provided: {original_url}")
        raise HTTPException(status_code=400, detail="Invalid URL")

    # Check cache first
    short_code = redis_client.get(f"url:{original_url}")
    if short_code:
        logger.info(f"URL found in cache: {original_url}")
        return {"short_url": f"http://localhost:8000/{short_code.decode()}"}

    # Generate short code
    short_code = generate_short_code()

    # Check if short_code exists
    while db.query(URL).filter(URL.short_code == short_code).first():
        short_code = generate_short_code()

    # Save to DB
    url_entry = URL(original_url=original_url, short_code=short_code)
    db.add(url_entry)
    db.commit()

    # Cache the mapping
    redis_client.set(f"url:{original_url}", short_code)
    redis_client.set(f"redirect:{short_code}", original_url)

    logger.info(f"Created short URL: {short_code} for {original_url}")
    return {"short_url": f"http://localhost:8000/{short_code}"}

@app.get("/{short_code}")
async def redirect(short_code: str):
    logger.info(f"Redirecting short code: {short_code}")
    # Check cache first
    original_url = redis_client.get(f"redirect:{short_code}")
    if original_url:
        original_url = original_url.decode()
        logger.info(f"URL found in cache: {original_url}")
    else:
        # Fetch from DB
        from .database import get_db
        db = next(get_db())
        url_entry = db.query(URL).filter(URL.short_code == short_code).first()
        if not url_entry:
            logger.warning(f"Short code not found: {short_code}")
            raise HTTPException(status_code=404, detail="URL not found")
        original_url = url_entry.original_url
        # Cache it
        redis_client.set(f"redirect:{short_code}", original_url)
        logger.info(f"URL cached: {original_url}")

    # Increment click count (use Redis for analytics)
    redis_client.incr(f"clicks:{short_code}")
    logger.info(f"Redirecting to: {original_url}")

    return RedirectResponse(url=original_url)

@app.get("/health")
async def health_check():
    try:
        # Check DB
        db = next(get_db())
        db.execute("SELECT 1")
        # Check Redis
        redis_client.ping()
        return {"status": "healthy"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unhealthy")