# Public Sector Pay Revision Dashboard (GitHub Pages + Auto-Updater)

This repository hosts the live **Public Sector Pay Revision Intelligence** website covering:
- **8th Central Pay Commission (8th CPC)**
- **4th Pay Revision Committee (4th PRC — CPSEs)**
- **West Bengal 7th Pay Commission**
- **Live News & Official Circulars** (archive from Jan 16, 2025 onward, auto-updated daily)

## 5-Minute Free Deployment on GitHub Pages

1. **Create a free public GitHub repository** (e.g., `pay-revision-dashboard`) at https://github.com/new.
2. **Upload all files from this bundle** (keeping the folder structure: `index.html`, `data.json`, `scripts/update_news.py`, and `.github/workflows/update-news.yml`).
3. **Turn on GitHub Pages:** Go to **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / `/ (root)` → Save**. Your live site URL (`https://<your-username>.github.io/pay-revision-dashboard/`) will go live in ~1 minute.
4. **Enable automatic daily updates:** Go to **Settings → Actions → General → Workflow permissions**, select **Read and write permissions**, and click **Save**.
5. **Run your first live backfill now:** Open the **Actions** tab → click **Daily Pay Revision News Update** → click **Run workflow**. It will immediately pull fresh headlines into `data.json` and redeploy your site, then continue running automatically every morning at **8:00 AM IST**.

## Updating Official DA / IDA Rates
Whenever an official Central DA, CPSE IDA, or West Bengal DA order is notified, click `data.json` directly in GitHub, press the **Edit (pencil)** icon, update the rate number (e.g., `currentDaPct` or `ida2017Curr`), and click **Commit changes**—your live website updates within 30 seconds.
