# main.py — Phase 7: FastAPI Backend
# This is the web server that the Lovable frontend will talk to
# It exposes two endpoints:
#   POST /analyze/profile  → scrapes a profile + runs full analysis
#   POST /analyze/post     → scrapes a single post and returns its data
#
# All scraping and analysis logic from Phases 4-6 lives here as functions
# FastAPI handles incoming requests, calls those functions, returns JSON results

import json
import re
import time
import requests
import pandas as pd
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ── App setup ─────────────────────────────────────────────────────────
app = FastAPI(
    title="X Profile Analyzer API",
    description="Scrape and analyze public X profiles and posts",
    version="1.0.0"
)

# CORS middleware — allows the Lovable frontend to call this API
# from a different domain without being blocked by the browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Config ────────────────────────────────────────────────────────────
import os
from dotenv import load_dotenv
load_dotenv()
SCRAPINGDOG_API_KEY = os.getenv("SCRAPINGDOG_API_KEY")

# ── Request models ────────────────────────────────────────────────────
# Pydantic models define and validate the shape of incoming request bodies

class ProfileRequest(BaseModel):
    username: str  # e.g. "osifo_goodness"
    tweet_ids: list[str]  # list of tweet IDs to analyze

class PostRequest(BaseModel):
    tweet_url: str  # e.g. "https://x.com/user/status/123456"

# ── Helper functions (reused from Phases 4-6) ─────────────────────────
def scrape_profile(username: str) -> dict:
    response = requests.get(
        "https://api.scrapingdog.com/x/profile",
        params={"api_key": SCRAPINGDOG_API_KEY, "profileId": username}
    )
    if response.status_code != 200:
        return {}
    try:
        user = response.json()["data"]["tweetResult"]["result"]["core"]["user_results"]["result"]
        core = user.get("core", {})
        legacy = user.get("legacy", {})
        return {
            "user_id":         user.get("rest_id"),
            "name":            core.get("name"),
            "username":        core.get("screen_name"),
            "bio":             legacy.get("description"),
            "location":        user.get("location", {}).get("location"),
            "created_at":      core.get("created_at"),
            "profile_image":   user.get("avatar", {}).get("image_url"),
            "profile_banner":  legacy.get("profile_banner_url"),
            "followers_count": legacy.get("followers_count"),
            "following_count": legacy.get("friends_count"),
            "tweets_count":    legacy.get("statuses_count"),
            "likes_count":     legacy.get("favourites_count"),
            "media_count":     legacy.get("media_count"),
            "listed_count":    legacy.get("listed_count"),
            "is_verified":     user.get("is_blue_verified"),
            "is_protected":    user.get("privacy", {}).get("protected"),
        }
    except KeyError:
        return {}

def scrape_post(tweet_id: str) -> dict:
    response = requests.get(
        "https://api.scrapingdog.com/x/post",
        params={"api_key": SCRAPINGDOG_API_KEY, "tweetId": tweet_id}
    )
    return response.json() if response.status_code == 200 else {}

def extract_tweet_id(url: str) -> str:
    match = re.search(r'/status/(\d+)', url)
    return match.group(1) if match else None

def parse_date(date_str: str):
    try:
        return datetime.strptime(date_str, "%a %b %d %H:%M:%S +0000 %Y")
    except:
        return None

def extract_hashtags(entities: dict) -> str:
    tags = entities.get("hashtags", []) if entities else []
    return ", ".join([f"#{t['text']}" for t in tags]) if tags else ""

def extract_mentions(entities: dict) -> str:
    mentions = entities.get("user_mentions", []) if entities else []
    return ", ".join([f"@{m['screen_name']}" for m in mentions]) if mentions else ""

def detect_content_type(post: dict) -> str:
    entities = post.get("entities", {})
    media = entities.get("media", [])
    urls = entities.get("urls", [])
    text = post.get("tweet", "")
    if media:
        media_types = [m.get("type", "") for m in media]
        if "video" in media_types or "animated_gif" in media_types:
            return "video"
        if "photo" in media_types:
            return "image"
    if urls:
        return "link"
    if text.startswith("@"):
        return "reply"
    return "text"

def calc_engagement_rate(post: dict) -> float:
    views = post.get("views", 0) or 0
    likes = post.get("likes", 0) or 0
    retweets = post.get("retweets", 0) or 0
    replies = post.get("reply", 0) or 0
    if views == 0:
        return 0
    return round((likes + retweets + replies) / views * 100, 2)

def build_analysis(posts: list, profile: dict) -> dict:
    # Builds the full analysis dict from a list of raw post objects
    rows = []
    for post in posts:
        date = parse_date(post.get("created_at", ""))
        entities = post.get("entities", {})
        rows.append({
            "tweet_id":        post.get("tweet_id"),
            "post_url":        post.get("post_url"),
            "text":            post.get("tweet", ""),
            "content_type":    detect_content_type(post),
            "hashtags":        extract_hashtags(entities),
            "mentions":        extract_mentions(entities),
            "char_count":      len(post.get("tweet", "")),
            "likes":           post.get("likes", 0) or 0,
            "retweets":        post.get("retweets", 0) or 0,
            "replies":         post.get("reply", 0) or 0,
            "quotes":          post.get("quotes", 0) or 0,
            "bookmarks":       post.get("bookmarks", 0) or 0,
            "views":           post.get("views", 0) or 0,
            "engagement_rate": calc_engagement_rate(post),
            "created_at":      date.isoformat() if date else None,
            "hour":            date.hour if date else None,
            "day_of_week":     date.strftime("%A") if date else None,
            "month":           date.strftime("%B") if date else None,
            "year":            date.year if date else None,
            "date":            str(date.date()) if date else None,
        })

    df = pd.DataFrame(rows).sort_values("created_at").reset_index(drop=True)

    # Posting habits
    day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    by_day = df["day_of_week"].value_counts().reindex(day_order).fillna(0).astype(int)
    by_hour = df["hour"].value_counts().sort_index()
    by_month = df["month"].value_counts()
    by_type = df["content_type"].value_counts()
    by_type_eng = df.groupby("content_type")["engagement_rate"].mean().round(2)

    # Hashtags
    all_hashtags = []
    for tags in df["hashtags"]:
        if tags:
            all_hashtags.extend([t.strip() for t in tags.split(",")])
    hashtag_counts = pd.Series(all_hashtags).value_counts().head(10).to_dict() if all_hashtags else {}

    # Mentions
    all_mentions = []
    for m in df["mentions"]:
        if m:
            all_mentions.extend([x.strip() for x in m.split(",")])
    mention_counts = pd.Series(all_mentions).value_counts().head(10).to_dict() if all_mentions else {}

    # Top posts
    top_posts = df.nlargest(5, "engagement_rate")[
        ["tweet_id", "date", "content_type", "likes", "retweets", "views", "engagement_rate", "text"]
    ].to_dict(orient="records")

    return {
        "profile": profile,
        "summary": {
            "total_posts_analyzed": len(df),
            "avg_likes":            round(df["likes"].mean(), 2),
            "avg_retweets":         round(df["retweets"].mean(), 2),
            "avg_replies":          round(df["replies"].mean(), 2),
            "avg_views":            round(df["views"].mean(), 2),
            "avg_engagement_rate":  round(df["engagement_rate"].mean(), 2),
            "most_active_day":      by_day.idxmax(),
            "most_active_hour":     int(by_hour.idxmax()),
            "top_content_type":     by_type.idxmax(),
        },
        "posting_habits": {
            "by_day":   by_day.to_dict(),
            "by_hour":  {int(k): int(v) for k, v in by_hour.items()},
            "by_month": by_month.to_dict(),
        },
        "content_types":      by_type.to_dict(),
        "engagement_by_type": by_type_eng.to_dict(),
        "top_hashtags":       hashtag_counts,
        "top_mentions":       mention_counts,
        "top_posts":          top_posts,
        "all_posts":          rows,
    }

# ── Routes ────────────────────────────────────────────────────────────

@app.get("/")
def root():
    # Health check — confirms the API is running
    return {
        "status": "running",
        "message": "X Profile Analyzer API v1.0",
        "endpoints": ["/analyze/profile", "/analyze/post", "/health"]
    }

@app.get("/health")
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/analyze/profile")
def analyze_profile(request: ProfileRequest):
    # Accepts a username and list of tweet IDs
    # Scrapes profile + all posts, runs full analysis, returns results

    if not request.username:
        raise HTTPException(status_code=400, detail="Username is required")

    if not request.tweet_ids:
        raise HTTPException(status_code=400, detail="At least one tweet ID is required")

    # Scrape profile
    profile = scrape_profile(request.username)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Could not fetch profile for @{request.username}")

    # Scrape each post
    posts = []
    failed = []
    for tweet_id in request.tweet_ids:
        post = scrape_post(tweet_id)
        if post:
            posts.append(post)
        else:
            failed.append(tweet_id)
        time.sleep(0.5)

    if not posts:
        raise HTTPException(status_code=404, detail="Could not scrape any posts")

    # Run analysis
    analysis = build_analysis(posts, profile)
    analysis["failed_ids"] = failed
    analysis["scraped_at"] = datetime.now().isoformat()

    return analysis

@app.post("/analyze/post")
def analyze_post(request: PostRequest):
    # Accepts a single tweet URL, extracts ID, scrapes and returns post data

    tweet_id = extract_tweet_id(request.tweet_url)
    if not tweet_id:
        raise HTTPException(status_code=400, detail="Could not extract tweet ID from URL")

    post = scrape_post(tweet_id)
    if not post:
        raise HTTPException(status_code=404, detail=f"Could not fetch post {tweet_id}")

    # Enrich with computed fields
    post["content_type"] = detect_content_type(post)
    post["engagement_rate"] = calc_engagement_rate(post)
    post["hashtags"] = extract_hashtags(post.get("entities", {}))
    post["mentions"] = extract_mentions(post.get("entities", {}))

    return post