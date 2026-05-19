import asyncio
import json
import re
from playwright.async_api import async_playwright, Page
from agents.model_router import router, TaskType
from db.model import JobApplication
from datetime import datetime
import uuid, os

# Paste your LinkedIn li_at cookie value here (from browser devtools → Application → Cookies)
LI_AT_COOKIE = os.getenv("LINKEDIN_LI_AT", "")

INDIA_KEYWORDS = {"india", "hyderabad", "bangalore", "bengaluru", "mumbai",
                  "pune", "chennai", "noida", "gurgaon", "remote"}

PARSE_PROMPT = """Extract job details from this LinkedIn job page HTML snippet.
Return ONLY JSON: {{"title":"...","company":"...","location":"...","description":"...","apply_url":"..."}}
HTML: {html}"""

class LinkedInCrawler:
    def __init__(self, profile: dict):
        self.profile = profile

    async def search_jobs(self, keywords: list[str], location: str = "India") -> list[dict]:
        """Search LinkedIn jobs using unofficial search URL + session cookie."""
        query = "%20".join(keywords[:3])
        search_url = (
            f"https://www.linkedin.com/jobs/search/"
            f"?keywords={query}&location={location}&f_TPR=r86400"  # last 24h
            f"&f_WT=2,1"  # remote + on-site
            f"&sortBy=DD"  # date descending
        )

        jobs = []
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled"]
            )
            ctx = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 800},
                locale="en-US",
            )

            # Inject session cookie if available (bypasses login wall)
            if LI_AT_COOKIE:
                await ctx.add_cookies([{
                    "name": "li_at",
                    "value": LI_AT_COOKIE,
                    "domain": ".linkedin.com",
                    "path": "/",
                    "httpOnly": True,
                    "secure": True,
                }])

            page = await ctx.new_page()

            # Block images/fonts to speed up
            await page.route("**/*.{png,jpg,jpeg,gif,webp,woff,woff2}", 
                           lambda r: r.abort())

            await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)

            # Scroll to load more results
            for _ in range(3):
                await page.keyboard.press("End")
                await page.wait_for_timeout(1500)

            job_cards = await page.query_selector_all(
                "li.jobs-search-results__list-item, "
                "div.job-search-card, "
                "li[data-occludable-job-id]"
            )

            print(f"[LinkedIn] Found {len(job_cards)} job cards")

            for card in job_cards[:30]:  # cap at 30 per search
                try:
                    job = await self._extract_card(card, page)
                    if job and self._is_india(job.get("location", "")):
                        jobs.append(job)
                except Exception as e:
                    print(f"[LinkedIn] Card parse error: {e}")
                    continue

            await browser.close()

        return jobs

    async def _extract_card(self, card, page: Page) -> dict | None:
        """Extract job data from a search result card."""
        # Try direct attribute extraction first (fast path)
        job_id = await card.get_attribute("data-occludable-job-id") or \
                 await card.get_attribute("data-job-id")

        title_el   = await card.query_selector("a.job-card-list__title, h3.base-search-card__title, a[data-tracking-control-name='public_jobs_jserp-result_search-card']")
        company_el = await card.query_selector("h4.base-search-card__subtitle, a.job-card-container__company-name, span.job-card-container__primary-description")
        loc_el     = await card.query_selector("span.job-card-container__metadata-item, span.job-search-card__location")
        link_el    = await card.query_selector("a[href*='/jobs/view/']")

        title   = (await title_el.inner_text()).strip()   if title_el   else ""
        company = (await company_el.inner_text()).strip() if company_el else ""
        loc     = (await loc_el.inner_text()).strip()     if loc_el     else ""
        href    = await link_el.get_attribute("href")     if link_el    else ""

        if not title:
            return None

        # Normalise URL
        if href and not href.startswith("http"):
            href = "https://www.linkedin.com" + href
        if job_id and not href:
            href = f"https://www.linkedin.com/jobs/view/{job_id}/"

        return {
            "id": str(uuid.uuid4()),
            "title": title,
            "company": company,
            "location": loc,
            "apply_url": href,
            "description": "",        # fetched lazily below if score passes
            "source": "linkedin",
            "discovered_at": datetime.utcnow().isoformat(),
        }

    async def fetch_job_description(self, job_url: str) -> str:
        """Fetch full JD for a job that passed initial title filter."""
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True,
                args=["--no-sandbox"])
            ctx = await browser.new_context()
            if LI_AT_COOKIE:
                await ctx.add_cookies([{
                    "name": "li_at", "value": LI_AT_COOKIE,
                    "domain": ".linkedin.com", "path": "/",
                    "httpOnly": True, "secure": True,
                }])
            page = await ctx.new_page()
            await page.route("**/*.{png,jpg,jpeg,gif,webp}", lambda r: r.abort())
            await page.goto(job_url, wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(2000)

            desc = ""
            for sel in [
                "div.show-more-less-html__markup",
                "div.description__text",
                "section.description",
                "div#job-details",
            ]:
                el = await page.query_selector(sel)
                if el:
                    desc = (await el.inner_text()).strip()
                    break

            await browser.close()
        return desc[:2000]

    async def _llm_parse_fallback(self, html_snippet: str) -> dict:
        """Use local LLM to parse messy HTML if CSS selectors fail."""
        prompt = PARSE_PROMPT.format(html=html_snippet[:1500])
        return await router.complete_json(TaskType.LINKEDIN_PARSE, prompt)

    def _is_india(self, location: str) -> bool:
        loc = location.lower()
        return any(kw in loc for kw in INDIA_KEYWORDS)


async def run_linkedin_search(profile: dict) -> list[JobApplication]:
    """Entry point called from Celery worker."""
    crawler = LinkedInCrawler(profile)
    keywords = profile.get("target_roles", ["Software Engineer"])[:2]
    raw_jobs = await crawler.search_jobs(keywords, location="India")

    applications = []
    for j in raw_jobs:
        # Lazy-fetch description only if title looks relevant
        title_lower = j["title"].lower()
        relevant = any(
            role.lower().split()[0] in title_lower
            for role in profile.get("target_roles", [])
        )
        if relevant and j.get("apply_url"):
            j["description"] = await crawler.fetch_job_description(j["apply_url"])
            await asyncio.sleep(2)  # polite delay

        app = JobApplication(
            id=j["id"],
            user_id=profile.get("user_id", "default"),
            company=j["company"],
            title=j["title"],
            location=j["location"],
            apply_url=j["apply_url"],
            description=j.get("description", ""),
            source="linkedin",
            status="discovered",
            discovered_at=datetime.utcnow(),
        )
        applications.append(app)

    return applications