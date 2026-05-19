from crawler.linkedin import run_linkedin_search
from celery import shared_task
from celery.utils.log import get_task_logger
import asyncio
from workers.match_task import match_and_apply_task as match_and_apply

logger = get_task_logger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=30)
async def scrape_company(company: dict, profile: dict, user_id: str):
    """
    Simulates the CareersPageScraper since the file is missing.
    In the future, create 'backend/crawler/careers_scraper.py'.
    """
    try:
        print(f"[Scraper] Accessing careers page for: {company['name']}")
        # Placeholder logic for the missing scraper
        # You would eventually move the Playwright logic from your scraper here
        await asyncio.sleep(2) 
        
        jobs = [] # Placeholder for discovered jobs
        
        for job in jobs:
            await match_and_apply(job, profile, user_id)
            
        return f"Finished {company['name']}"
    except Exception as e:
        logger.error(f"Error scraping {company['name']}: {e}")
        return None

import asyncio
import logging
from crawler.linkedin import run_linkedin_search 
from crawler.naukri import scrape_naukri
from workers.match_task import match_and_apply_task 

logger = logging.getLogger(__name__)

# NO DECORATOR HERE
async def scrape_company(company: dict, profile: dict, user_id: str):
    try:
        print(f"[Scraper] Accessing careers page for: {company['name']}")
        await asyncio.sleep(2) 
        return f"Finished {company['name']}"
    except Exception as e:
        logger.error(f"Error scraping {company['name']}: {e}")
        return None

# NO DECORATOR HERE
async def scrape_linkedin(profile: dict, user_id: str):
    try:
        # Note: Use await directly, REMOVE asyncio.run()
        jobs = await run_linkedin_search(profile)
        for job in jobs:
            await match_and_apply_task(job, profile, user_id)
    except Exception as e:
        logger.error(f"LinkedIn error: {e}")

# NO DECORATOR HERE
async def scrape_naukri(profile: dict, user_id: str):
    try:
        keywords = profile.get("target_roles", ["Software Engineer"])
        # Note: Use await directly, REMOVE asyncio.run()
        jobs = await scrape_naukri(keywords)
        for job in jobs:
            await match_and_apply_task(job, profile, user_id)
    except Exception as e:
        logger.error(f"Naukri error: {e}")
        
# def scrape_company_task(self, company: dict, profile: dict, user_id: str):
#     """Scrape one careers page."""
#     from crawler.careers_scraper import CareersPageScraper
#     from workers.match_task import match_and_apply_task

#     async def run():
#         scraper = CareersPageScraper(profile)
#         jobs = []
#         async for job in scraper.scrape_company(company):
#             jobs.append(job)
#         return jobs

#     try:
#         jobs = asyncio.run(run())
#         logger.info(f"[scrape] {company['name']} → {len(jobs)} jobs")
#         for job in jobs:
#             match_and_apply_task.delay(job, profile, user_id)
#     except Exception as exc:
#         raise self.retry(exc=exc)


# @shared_task(bind=True, max_retries=2, default_retry_delay=60)
# def scrape_linkedin_task(self, profile: dict, user_id: str):
#     """Scrape LinkedIn for the profile's target roles."""
#     from crawler.linkedin import run_linkedin_search
#     from workers.match_task import match_and_apply_task

#     try:
#         jobs = asyncio.run(run_linkedin_search(profile))
#         logger.info(f"[linkedin] Found {len(jobs)} jobs")
#         for job in jobs:
#             match_and_apply_task.delay(
#                 {
#                     "id": str(job.id) if job.id else "",
#                     "company": job.company,
#                     "title": job.title,
#                     "location": job.location,
#                     "apply_url": job.apply_url,
#                     "description": job.description,
#                     "source": "linkedin",
#                 },
#                 profile, user_id
#             )
#     except Exception as exc:
#         raise self.retry(exc=exc)


# @shared_task(bind=True, max_retries=2)
# def scrape_naukri_task(self, profile: dict, user_id: str):
#     """Scrape Naukri.com."""
#     from crawler.naukri import scrape_naukri
#     from workers.match_task import match_and_apply_task

#     keywords = profile.get("target_roles", ["Software Engineer"])
#     try:
#         jobs = asyncio.run(scrape_naukri(keywords))
#         logger.info(f"[naukri] Found {len(jobs)} jobs")
#         for job in jobs:
#             match_and_apply_task.delay(job, profile, user_id)
#     except Exception as exc:
#         raise self.retry(exc=exc)