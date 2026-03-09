# 🐦 X Profile Analyzer

A public web app that lets anyone analyze a public X (Twitter) profile or post.
Paste a link → get instant insights on posting habits, content types, and engagement.

Live at: *coming soon*

---

## ✨ Features

- **Profile Analysis** — followers, bio, verified status, total tweets, media count
- **Posting Habits** — most active days, hours, and months
- **Content Breakdown** — text, image, video, link, reply distribution
- **Engagement Metrics** — likes, retweets, replies, views, and engagement rate per post
- **Hashtag & Mention Tracking** — top hashtags and most mentioned accounts
- **Top Posts** — ranked by engagement rate
- **Export** — download results as CSV or JSON

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Frontend UI | React (via Lovable) |
| Frontend Hosting | Render |
| Backend API | Python + FastAPI |
| Backend Hosting | Render |
| Scraping Engine | Scrapingdog API |
| Database / Cache | Supabase *(coming soon)* |
| Version Control | GitHub |

---

## 🚀 How It Works

1. User pastes an X profile URL or post URL into the app
2. Frontend sends the URL to the FastAPI backend
3. Backend calls Scrapingdog API to scrape profile + post data
4. Data is cleaned, structured, and analyzed with pandas
5. Results are returned as JSON and displayed as interactive cards and charts

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/health` | Server status |
| POST | `/analyze/profile` | Analyze a public X profile |
| POST | `/analyze/post` | Analyze a single X post |

### Example Request — Profile Analysis
```json
POST /analyze/profile
{
  "username": "osifo_goodness",
  "tweet_ids": [
    "2030500140830666996",
    "2029235742556250193"
  ]
}
```

### Example Request — Post Analysis
```json
POST /analyze/post
{
  "tweet_url": "https://x.com/osifo_goodness/status/2030500140830666996"
}
```

---

## ⚙️ Local Setup
```bash
# Clone the repo
git clone https://github.com/Osifo1/x-profile-analyzer.git
cd x-profile-analyzer

# Install dependencies
pip install -r requirements.txt

# Create .env file
echo SCRAPINGDOG_API_KEY=your_key_here > .env

# Run the server
uvicorn main:app --reload
```

Then open **http://127.0.0.1:8000/docs** to explore the API.

---

## 📋 Input Format

Create a `tweet_urls.txt` file with one X post URL per line.
Any format works — with or without query parameters:
```
https://x.com/username/status/1234567890
https://x.com/username/status/1234567890?s=20
https://twitter.com/username/status/1234567890?s=46&t=abc
```

---

## 🗺 Roadmap

- [x] FastAPI backend with profile + post scraping
- [x] Posting habits analysis
- [x] Content type detection
- [x] Engagement rate calculation
- [x] Hashtag and mention tracking
- [ ] Lovable frontend UI
- [ ] Deploy to Render
- [ ] Supabase caching
- [ ] CSV / JSON export
- [ ] Date range filtering
- [ ] Multi-profile comparison

---

## ⚠️ Disclaimer

This tool only scrapes **publicly available** data from public X profiles.
It is intended for personal, educational, and research use only.
Please use responsibly and in accordance with X's Terms of Service.

---

## 👤 Author

Built by [Osifo Goodness](https://github.com/Osifo1)