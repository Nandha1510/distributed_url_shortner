from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
import redis
import os
from ..database import get_db
from ..models import URL

router = APIRouter()

redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))

@router.get("/{short_code}")
async def get_analytics(short_code: str, db: Session = Depends(get_db)):
    # Get clicks from Redis
    clicks = redis_client.get(f"clicks:{short_code}")
    clicks = int(clicks.decode()) if clicks else 0

    # Get URL details from DB
    url_entry = db.query(URL).filter(URL.short_code == short_code).first()
    if not url_entry:
        raise HTTPException(status_code=404, detail="URL not found")

    return {
        "short_code": short_code,
        "original_url": url_entry.original_url,
        "created_at": url_entry.created_at,
        "clicks": clicks
    }