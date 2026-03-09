# analysis.py — Phase 6: Full analysis of scraped X profile data
# Takes the clean posts_df and profile_df from Phase 5
# and generates all the insights we need for the dashboard
#
# Analysis sections:
#   1. Posting habits — by hour, day of week, month
#   2. Content type breakdown — what types of posts dominate
#   3. Engagement analysis — best performing posts, averages by type
#   4. Hashtag analysis — most used hashtags
#   5. Mention analysis — most mentioned accounts
#   6. Summary stats — top level numbers for the dashboard cards

import json
import pandas as pd
from datetime import datetime

# ── Load and rebuild DataFrames (reusing Phase 5 logic) ───────────────
print("📂 Loading scraped_data.json...")
with open("scraped_data.json") as f:
    raw = json.load(f)

def parse_date(date_str):
    try:
        return datetime.strptime(date_str, "%a %b %d %H:%M:%S +0000 %Y")
    except:
        return None

def extract_hashtags(entities):
    if not entities:
        return ""
    tags = entities.get("hashtags", [])
    return ", ".join([f"#{t['text']}" for t in tags]) if tags else ""

def extract_mentions(entities):
    if not entities:
        return ""
    mentions = entities.get("user_mentions", [])
    return ", ".join([f"@{m['screen_name']}" for m in mentions]) if mentions else ""

def detect_content_type(post):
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
    views = post.get("views", 0) or 0
    likes = post.get("likes", 0) or 0
    retweets = post.get("retweets", 0) or 0
    replies = post.get("reply", 0) or 0
    if views == 0:
        return 0
    return round((likes + retweets + replies) / views * 100, 2)

rows = []
for post in raw["posts"]:
    date = parse_date(post.get("created_at", ""))
    entities = post.get("entities", {})
    row = {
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
        "created_at":      date,
        "hour":            date.hour if date else None,
        "day_of_week":     date.strftime("%A") if date else None,
        "month":           date.strftime("%B") if date else None,
        "year":            date.year if date else None,
        "date":            date.date() if date else None,
    }
    rows.append(row)

posts_df = pd.DataFrame(rows).sort_values("created_at").reset_index(drop=True)
profile = raw["profile"]

print(f"✅ Loaded {len(posts_df)} posts for @{raw['username']}\n")
print("=" * 55)

# ── 1. PROFILE SUMMARY CARD ───────────────────────────────────────────
print("\n📌 1. PROFILE SUMMARY")
print(f"   Name:        {profile['name']}")
print(f"   Username:    @{profile['username']}")
print(f"   Bio:         {profile['bio'][:60]}...")
print(f"   Location:    {profile['location']}")
print(f"   Followers:   {profile['followers_count']}")
print(f"   Following:   {profile['following_count']}")
print(f"   Total tweets:{profile['tweets_count']}")
print(f"   Verified:    {profile['is_verified']}")

# ── 2. POSTING HABITS ─────────────────────────────────────────────────
print("\n📅 2. POSTING HABITS")

# By day of week
day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
by_day = posts_df["day_of_week"].value_counts().reindex(day_order).fillna(0).astype(int)
print("\n   Posts by day of week:")
for day, count in by_day.items():
    bar = "█" * count
    print(f"   {day:<12} {bar} ({count})")

# By hour
by_hour = posts_df["hour"].value_counts().sort_index()
print("\n   Posts by hour (UTC):")
for hour, count in by_hour.items():
    bar = "█" * count
    print(f"   {hour:02d}:00  {bar} ({count})")

# By month
by_month = posts_df["month"].value_counts()
print("\n   Posts by month:")
for month, count in by_month.items():
    bar = "█" * count
    print(f"   {month:<12} {bar} ({count})")

most_active_day = by_day.idxmax()
most_active_hour = by_hour.idxmax()
print(f"\n   🏆 Most active day:  {most_active_day}")
print(f"   🏆 Most active hour: {most_active_hour:02d}:00 UTC")

# ── 3. CONTENT TYPE BREAKDOWN ─────────────────────────────────────────
print("\n🎨 3. CONTENT TYPE BREAKDOWN")
by_type = posts_df["content_type"].value_counts()
total = len(posts_df)
for ctype, count in by_type.items():
    pct = round(count / total * 100, 1)
    bar = "█" * count
    print(f"   {ctype:<10} {bar} ({count} posts, {pct}%)")

# ── 4. ENGAGEMENT ANALYSIS ────────────────────────────────────────────
print("\n💬 4. ENGAGEMENT ANALYSIS")
print(f"\n   Average per post:")
print(f"   ❤️  Likes:           {posts_df['likes'].mean():.1f}")
print(f"   🔁 Retweets:        {posts_df['retweets'].mean():.1f}")
print(f"   💬 Replies:         {posts_df['replies'].mean():.1f}")
print(f"   👁️  Views:           {posts_df['views'].mean():.1f}")
print(f"   📊 Engagement rate: {posts_df['engagement_rate'].mean():.2f}%")

# Engagement by content type
print(f"\n   Avg engagement rate by content type:")
by_type_eng = posts_df.groupby("content_type")["engagement_rate"].mean().round(2)
for ctype, rate in by_type_eng.items():
    print(f"   {ctype:<10} {rate}%")

# Top posts by engagement rate
print(f"\n   🏆 Top posts by engagement rate:")
top_posts = posts_df.nlargest(3, "engagement_rate")[
    ["date", "content_type", "likes", "views", "engagement_rate", "text"]
]
for _, row in top_posts.iterrows():
    print(f"   [{row['date']}] {row['content_type'].upper()} | "
          f"❤️ {row['likes']} | 👁️ {row['views']} | "
          f"📊 {row['engagement_rate']}% | "
          f"\"{row['text'][:50]}...\"")

# ── 5. HASHTAG ANALYSIS ───────────────────────────────────────────────
print("\n#️⃣  5. HASHTAG ANALYSIS")
all_hashtags = []
for tags in posts_df["hashtags"]:
    if tags:
        all_hashtags.extend([t.strip() for t in tags.split(",")])

if all_hashtags:
    hashtag_counts = pd.Series(all_hashtags).value_counts()
    print(f"   Top hashtags:")
    for tag, count in hashtag_counts.head(10).items():
        bar = "█" * count
        print(f"   {tag:<25} {bar} ({count})")
else:
    print("   No hashtags found in scraped posts")

# ── 6. MENTION ANALYSIS ───────────────────────────────────────────────
print("\n👥 6. MENTION ANALYSIS")
all_mentions = []
for m in posts_df["mentions"]:
    if m:
        all_mentions.extend([x.strip() for x in m.split(",")])

if all_mentions:
    mention_counts = pd.Series(all_mentions).value_counts()
    print(f"   Top mentions:")
    for mention, count in mention_counts.head(10).items():
        bar = "█" * count
        print(f"   {mention:<25} {bar} ({count})")
else:
    print("   No mentions found in scraped posts")

# ── 7. SAVE ANALYSIS RESULTS ─────────────────────────────────────────
print("\n💾 Saving analysis results...")

analysis_output = {
    "username": raw["username"],
    "analyzed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "summary": {
        "total_posts_analyzed": len(posts_df),
        "avg_likes": round(posts_df["likes"].mean(), 2),
        "avg_retweets": round(posts_df["retweets"].mean(), 2),
        "avg_replies": round(posts_df["replies"].mean(), 2),
        "avg_views": round(posts_df["views"].mean(), 2),
        "avg_engagement_rate": round(posts_df["engagement_rate"].mean(), 2),
        "most_active_day": most_active_day,
        "most_active_hour": int(most_active_hour),
        "top_content_type": by_type.idxmax(),
    },
    "posting_habits": {
        "by_day": by_day.to_dict(),
        "by_hour": by_hour.to_dict(),
        "by_month": by_month.to_dict(),
    },
    "content_types": by_type.to_dict(),
    "engagement_by_type": by_type_eng.to_dict(),
    "top_hashtags": hashtag_counts.head(10).to_dict() if all_hashtags else {},
    "top_mentions": mention_counts.head(10).to_dict() if all_mentions else {},
}

with open("analysis_results.json", "w") as f:
    json.dump(analysis_output, f, indent=2)

print("✅ Saved to analysis_results.json")
print("\n" + "=" * 55)
print("🎉 Analysis complete!")
print("=" * 55)