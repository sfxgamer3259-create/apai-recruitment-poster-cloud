# APAI AI Creative Recruitment Engine — 24/7 Zero-PC Cloud Edition (RM 0.00)

Automated cloud recruitment poster generator & Facebook Page publisher for **APAI COWAY** (`TEAM APAI | COWAY TAWAU`, Tawau, Sabah, Malaysia).

## Architecture (RM 0.00/month • Zero PC Required)
- **Scheduler & Renderer:** GitHub Actions (`cron: '0 2 * * *'` = **10:00 AM MYT daily**) + Playwright Chromium HTML5/CSS3 Studio Renderer (`1080×1350`, `4:5`).
- **AI Copy & Compliance:** Gemini Free Tier (`gemini-3.5-flash-lite`) with anti-repetition history (`data/published_history.json`) and strict Coway compliance filters (no guaranteed salary or RM claims).
- **Photorealistic Studio Bases:** 6 zero-text commercial photography bases featuring Apai (`studio_bases/`), rotated across 3 agency templates (`templates/`).
- **Facebook Auto-Publishing & Telegram Links:** Zapier Cloud Workflow (`APAI Recruitment Poster Auto-Publisher`) publishes automatically to **COWAY APAI** and **Coway Tawau** and delivers both live post links to **Telegram `@apairecruitbot`**.

## Required GitHub Repository Secrets (Never Committed)
- `GEMINI_API_KEY`
- `ZAPIER_WEBHOOK_URL`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
