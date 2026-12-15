import os
import re
import json
import time
import traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

try:
    from jobspy import scrape_jobs
except ImportError as e:
    print(f"❌ 無法載入 jobspy: {e}")
    raise

TORONTO_TZ = ZoneInfo("America/Toronto")
DATA_FILE = "jobs.json"
CONFIG_FILE = "keywords.json"
RETENTION_DAYS = 14

DEFAULT_KEYWORDS = [
    "Sales Manager",
    "HVAC Sales",
    "E-Commerce Operations",
    "Shopify Manager",
    "Pharmaceutical Sales Representative",
    "Medical Sales Representative",
    "Territory Manager Healthcare",
    "Bilingual Sales Mandarin Cantonese",
    "Key Account Manager"
]


def normalize_key(company: str, title: str) -> str:
    c = re.sub(r"[^a-z0-9]", "", (company or "").lower())
    t = re.sub(r"[^a-z0-9]", "", (title or "").lower())
    return f"{c}_{t}"


def format_salary(row) -> str:
    min_amt = row.get("min_amount")
    max_amt = row.get("max_amount")
    interval = row.get("interval") or ""
    currency = row.get("currency") or "CAD"

    try:
        if min_amt is not None and max_amt is not None:
            min_s, max_s = str(min_amt).lower(), str(max_amt).lower()
            if min_s not in ("nan", "none", "") and max_s not in ("nan", "none", ""):
                return f"{currency} ${float(min_amt):,.0f} - ${float(max_amt):,.0f} {interval}".strip()
        if min_amt is not None and str(min_amt).lower() not in ("nan", "none", ""):
            return f"{currency} ${float(min_amt):,.0f}+ {interval}".strip()
    except Exception:
        pass
    return ""


def load_existing_jobs():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            payload = json.load(f)
            return payload.get("jobs", []) if isinstance(payload, dict) else []
    except Exception as e:
        print(f"⚠️ 讀取舊 jobs.json 失敗，將重新建立: {e}")
        return []


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ keywords.json 格式有誤 ({e})，改用預設關鍵字")
    return {
        "location": "Toronto, ON",
        "radius_km": 50,
        "hours_old": 24,
        "results_per_keyword": 25,
        "keywords": DEFAULT_KEYWORDS
    }


def main():
    cfg = load_config()
    location = cfg.get("location", "Toronto, ON")
    distance_miles = max(1, round(cfg.get("radius_km", 50) * 0.621371))
    hours_old = cfg.get("hours_old", 24)
    results_wanted = cfg.get("results_per_keyword", 25)
    keywords = cfg.get("keywords", DEFAULT_KEYWORDS)

    now_toronto = datetime.now(TORONTO_TZ)
    cutoff_dt = now_toronto - timedelta(days=RETENTION_DAYS)

    existing_jobs = load_existing_jobs()
    kept_jobs = []
    seen_urls = set()
    seen_signatures = set()

    for job in existing_jobs:
        fetched_str = job.get("fetched_at")
        try:
            fetched_dt = datetime.fromisoformat(fetched_str)
            if fetched_dt.tzinfo is None:
                fetched_dt = fetched_dt.replace(tzinfo=TORONTO_TZ)
            if fetched_dt < cutoff_dt:
                continue
        except Exception:
            pass

        kept_jobs.append(job)
        if job.get("url"):
            seen_urls.add(job["url"])
        seen_signatures.add(normalize_key(job.get("company", ""), job.get("title", "")))

    print(f"保留 14 日內舊職位: {len(kept_jobs)} 份")

    new_jobs = []
    for kw in keywords:
        print(f"🔍 搜尋: [{kw}] ({location}, {distance_miles} miles, 過去 {hours_old}h)")
        for site in ["indeed", "linkedin"]:
            try:
                df = scrape_jobs(
                    site_name=[site],
                    search_term=kw,
                    location=location,
                    distance=distance_miles,
                    results_wanted=results_wanted,
                    hours_old=hours_old,
                    country_indeed="Canada"
                )

                if df is None or df.empty:
                    continue

                for _, row in df.iterrows():
                    title = str(row.get("title") or "").strip()
                    company = str(row.get("company") or "Unknown Company").strip()
                    job_url = str(row.get("job_url") or "").strip()
                    desc = str(row.get("description") or "").strip()
                    job_loc = str(row.get("location") or location).strip()
                    date_posted = str(row.get("date_posted") or now_toronto.strftime("%Y-%m-%d"))

                    if not title or not job_url or job_url.lower() == "nan":
                        continue

                    sig = normalize_key(company, title)
                    if job_url in seen_urls or sig in seen_signatures:
                        continue

                    seen_urls.add(job_url)
                    seen_signatures.add(sig)

                    job_id = f"{site}_{abs(hash(job_url))}"
                    new_jobs.append({
                        "id": job_id,
                        "title": title,
                        "company": company,
                        "location": job_loc,
                        "site": site.capitalize(),
                        "keyword": kw,
                        "salary": format_salary(row),
                        "date_posted": date_posted,
                        "fetched_at": now_toronto.isoformat(),
                        "url": job_url,
                        "description": desc[:4000]
                    })
                    print(f"  ✅ [新增] {title} @ {company} ({site})")

            except Exception as e:
                print(f"  ⚠️ 抓取 {site} ({kw}) 跳過: {e}")

            time.sleep(2)

    final_jobs = new_jobs + kept_jobs

    output = {
        "updated_at": now_toronto.strftime("%Y-%m-%d %H:%M:%S"),
        "total_count": len(final_jobs),
        "new_added": len(new_jobs),
        "keywords_used": keywords,
        "jobs": final_jobs
    }

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"🎉 完成！本次新增 {len(new_jobs)} 份，池內共 {len(final_jobs)} 份職位。")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"❌ 執行發生未預期錯誤: {exc}")
        traceback.print_exc()
        exit(1)
