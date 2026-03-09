# analyze.py — Phase 5: Clean & structure raw JSON into pandas DataFrame
# Loads scraped_data.json and transforms it into two clean DataFrames:
#   1. profile_df  — one row with all profile metadata
#   2. posts_df    — one row per post with all fields normalized and typed correctly
#
# Key cleaning steps:
#   - Parse created_at strings into proper datetime objects
#   - Extract hashtags, mentions, media type from nested entities
#   - Classify content type (text, image, video, link, thread)
#   - Calculate engagement rate per post
#   - Add time-based columns (hour, day of week, month) for habit analysis

import json
import pandas as pd
from datetime import datetime

# ── Load raw JSON ─────────────────────────────────────────────────────
print("📂 Loading scraped_data.json...")
with open("scraped_data.json") as f:
    raw = json.load(f)

print(f"✅ Loaded: {raw['total_posts_scraped']} posts for @{raw['username']}\n")

# ── Build profile DataFrame ───────────────────────────────────────────
print("👤 Building profile DataFrame...")
profile_df = pd.DataFrame([raw["profile"]])
print(f"✅ Profile DataFrame: {profile_df.shape[0]} row, {profile_df.shape[1]} columns\n")

# ── Helper functions ──────────────────────────────────────────────────
def parse_date(date_str):
    # Parses X date format: "Sun Mar 08 04:25:33 +0000 2026"
    try:
        return datetime.strptime(date_str, "%a %b %d %H:%M:%S +0000 %Y")
    except:
        return None

def extract_hashtags(entities):
    # Returns a comma-separated string of hashtags from entities object
    if not entities:
        return ""
    tags = entities.get("hashtags", [])
    return ", ".join([f"#{t['text']}" for t in tags]) if tags else ""

def extract_mentions(entities):
    # Returns a comma-separated string of @mentions from entities object
    if not entities:
        return ""
    mentions = entities.get("user_mentions", [])
    return ", ".join([f"@{m['screen_name']}" for m in mentions]) if mentions else ""

def detect_content_type(post):
    # Classifies post into one of: text, image, video, link, thread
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

def calc_engagement_rate(post):
    # Engagement rate = (likes + retweets + replies) / views * 100
    # Returns 0 if views is 0 to avoid division by zero
    views = post.get("views", 0) or 0
    likes = post.get("likes", 0) or 0
    retweets = post.get("retweets", 0) or 0
    replies = post.get("reply", 0) or 0
    if views == 0:
        return 0
    return round((likes + retweets + replies) / views * 100, 2)

# ── Build posts DataFrame ─────────────────────────────────────────────
print("📊 Building posts DataFrame...")

rows = []
for post in raw["posts"]:
    date = parse_date(post.get("created_at", ""))
    entities = post.get("entities", {})

    row = {
        # Identity
        "tweet_id":         post.get("tweet_id"),
        "post_url":         post.get("post_url"),

        # Content
        "text":             post.get("tweet", ""),
        "full_text":        post.get("full_tweet", ""),
        "content_type":     detect_content_type(post),
        "hashtags":         extract_hashtags(entities),
        "mentions":         extract_mentions(entities),
        "char_count":       len(post.get("tweet", "")),

        # Engagement
        "likes":            post.get("likes", 0) or 0,
        "retweets":         post.get("retweets", 0) or 0,
        "replies":          post.get("reply", 0) or 0,
        "quotes":           post.get("quotes", 0) or 0,
        "bookmarks":        post.get("bookmarks", 0) or 0,
        "views":            post.get("views", 0) or 0,
        "engagement_rate":  calc_engagement_rate(post),

        # Time
        "created_at":       date,
        "hour":             date.hour if date else None,
        "day_of_week":      date.strftime("%A") if date else None,
        "month":            date.strftime("%B") if date else None,
        "year":             date.year if date else None,
        "date":             date.date() if date else None,
    }
    rows.append(row)

posts_df = pd.DataFrame(rows)

# Sort by date ascending
posts_df = posts_df.sort_values("created_at").reset_index(drop=True)

print(f"✅ Posts DataFrame: {posts_df.shape[0]} rows, {posts_df.shape[1]} columns\n")

# ── Preview ───────────────────────────────────────────────────────────
print("📋 Preview of posts DataFrame:")
print(posts_df[["date", "content_type", "likes", "retweets", "views", "engagement_rate", "hashtags"]].to_string())

print("\n📋 Data types:")
print(posts_df.dtypes)

print("\n📋 Basic stats:")
print(posts_df[["likes", "retweets", "replies", "views", "engagement_rate"]].describe().round(2))