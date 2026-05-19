import httpx
from bs4 import BeautifulSoup
from db.model import JobApplication
from datetime import datetime
import uuid

NAUKRI_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml",
}

async def scrape_naukri(keywords: list[str], location: str = "Hyderabad") -> list[dict]:
    query = "+".join(keywords[:3])
    url = f"https://www.naukri.com/{query.lower().replace('+','-')}-jobs-in-{location.lower()}"

    async with httpx.AsyncClient(headers=NAUKRI_HEADERS, follow_redirects=True) as client:
        resp = await client.get(url, timeout=15)

    soup = BeautifulSoup(resp.text, "html.parser")
    jobs = []

    for card in soup.select("article.jobTuple"):
        title_el = card.select_one("a.title")
        company_el = card.select_one("a.subTitle")
        loc_el = card.select_one("li.location span")
        link = title_el["href"] if title_el else None

        if title_el and company_el and link:
            jobs.append({
                "title": title_el.get_text(strip=True),
                "company": company_el.get_text(strip=True),
                "location": loc_el.get_text(strip=True) if loc_el else location,
                "apply_url": link,
                "source": "naukri",
            })

    return jobs