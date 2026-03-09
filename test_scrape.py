# scraper.py — Master scraper (v1.0)
# Combines profile scraping + post loop into one clean script
# Input:  username + tweet_urls.txt file
# Output: scraped_data.json with profile + all posts combined
#
# Flow:
#   1. Scrape profile metadata once
#   2. Load tweet URLs from file
#   3. Deduplicate and extract tweet IDs
#   4. Loop through each ID and scrape full post data
#   5. Save everything to scraped_data.json

import requests
import json
import re
import time

API_KEY = "69aed15411bad3feec83c6c5"
USERNAME = "osifo_goodness"

# ── FUNCTION: Scrape profile ──────────────────────────────────────────
def scrape_profile(username):
    print(f"👤 Scraping profile for @{username}...")
    response = requests.get(
        "https://api.scrapingdog.com/x/profile",
        params={"api_key": API_KEY, "profileId": username}
    )

    if response.status_code != 200:
        print(f"❌ Profile fetch failed: {response.status_code}")
        return {}

    try:
        user = response.json()["data"]["tweetResult"]["result"]["core"]["user_results"]["result"]
        core = user.get("core", {})
        legacy = user.get("legacy", {})
        profile = {
            "user_id": user.get("rest_id"),
            "name": core.get("name"),
            "username": core.get("screen_name"),
            "bio": legacy.get("description"),
            "location": user.get("location", {}).get("location"),
            "created_at": core.get("created_at"),
            "profile_image": user.get("avatar", {}).get("image_url"),
            "profile_banner": legacy.get("profile_banner_url"),
            "followers_count": legacy.get("followers_count"),
            "following_count": legacy.get("friends_count"),
            "tweets_count": legacy.get("statuses_count"),
            "likes_count": legacy.get("favourites_count"),
            "media_count": legacy.get("media_count"),
            "listed_count": legacy.get("listed_count"),
            "is_verified": user.get("is_blue_verified"),
            "is_protected": user.get("privacy", {}).get("protected"),
        }
        print(f"✅ Profile: {profile['name']} | "
              f"Followers: {profile['followers_count']} | "
              f"Tweets: {profile['tweets_count']}\n")
        return profile
    except KeyError as e:
        print(f"❌ Could not parse profile: {e}")
        return {}

# ── FUNCTION: Extract tweet ID from any URL format ────────────────────
def extract_tweet_id(url):
    # Works with all formats:
    # https://x.com/user/status/123456
    # https://x.com/user/status/123456?s=20
    # https://twitter.com/user/status/123456?s=46&t=abc
    match = re.search(r'/status/(\d+)', url)
    return match.group(1) if match else None

# ── FUNCTION: Scrape a single post by tweet ID ───────────────────────
def scrape_post(tweet_id):
    response = requests.get(
        "https://api.scrapingdog.com/x/post",
        params={"api_key": API_KEY, "tweetId": tweet_id}
    )
    if response.status_code == 200:
        return response.json()
    return None

# ── MAIN: Run the full scrape ─────────────────────────────────────────
def main():
    print("=" * 55)
    print("   🐦 X Profile Analyzer — Master Scraper v1.0")
    print("=" * 55 + "\n")

    # Step 1 — Profile
    profile = scrape_profile(USERNAME)

    # Step 2 — Load URLs
    with open("tweet_urls.txt") as f:
        raw_urls = [line.strip() for line in f if line.strip()]

    print(f"📋 Found {len(raw_urls)} URLs in tweet_urls.txt")

    # Step 3 — Deduplicate IDs
    seen = set()
    tweet_ids = []
    for url in raw_urls:
        tid = extract_tweet_id(url)
        if tid and tid not in seen:
            seen.add(tid)
            tweet_ids.append(tid)
        elif tid in seen:
            print(f"   ⚠️  Duplicate skipped: {tid}")
        else:
            print(f"   ❌ Could not parse: {url}")

    print(f"🔢 Unique tweets to scrape: {len(tweet_ids)}\n")

    # Step 4 — Loop and scrape each post
    all_posts = []
    failed = []

    for i, tweet_id in enumerate(tweet_ids):
        print(f"🔍 [{i+1}/{len(tweet_ids)}] Scraping {tweet_id}...")
        post = scrape_post(tweet_id)

        if post:
            all_posts.append(post)
            print(f"   ✅ '{post.get('tweet', '')[:60]}...' | "
                  f"❤️ {post.get('likes', 0)} | "
                  f"🔁 {post.get('retweets', 0)} | "
                  f"👁️ {post.get('views', 0)}")
        else:
            print(f"   ❌ Failed to scrape {tweet_id}")
            failed.append(tweet_id)

        time.sleep(1)  # respectful delay between requests

    # Step 5 — Save master JSON
    master = {
        "username": USERNAME,
        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "profile": profile,
        "total_posts_scraped": len(all_posts),
        "total_failed": len(failed),
        "failed_ids": failed,
        "posts": all_posts
    }

    with open("scraped_data.json", "w") as f:
        json.dump(master, f, indent=2)

    print(f"\n{'=' * 55}")
    print(f"🎉 Scraping complete!")
    print(f"   ✅ Posts scraped:  {len(all_posts)}")
    print(f"   ❌ Posts failed:   {len(failed)}")
    print(f"   💾 Saved to:       scraped_data.json")
    print(f"{'=' * 55}")

main()