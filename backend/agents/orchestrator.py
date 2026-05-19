import asyncio
from agents.company_discovery import discover_companies
# Importing the actual async functions, not Celery tasks
from workers.scrape_task import scrape_company, scrape_linkedin, scrape_naukri 
from db.session import get_db
from db.model import Profile, Company

async def run_full_pipeline(user_id: str):
    """
    Orchestrates the discovery and scraping process using native asyncio.
    """
    db = next(get_db())
    profile_row = db.query(Profile).filter(Profile.user_id == user_id).first()
    
    if not profile_row:
        print(f"[Orchestrator] Profile not found for {user_id}")
        return

    profile = profile_row.to_dict()

    # --- Step 1: Company Discovery ---
    saved_companies = db.query(Company).filter(
        Company.user_id == user_id, 
        Company.is_active == True
    ).all()

    if not saved_companies:
        print(f"[Orchestrator] No saved companies — running discovery agent...")
        discovered = await discover_companies(profile)
        for co in discovered:
            db.add(Company(user_id=user_id, source="agent", **co))
        db.commit()
        # Refresh local variable from DB
        companies_to_scrape = discovered
    else:
        companies_to_scrape = [
            {"name": c.name, "careers_url": c.careers_url, "domain": c.domain} 
            for c in saved_companies
        ]

    print(f"[Orchestrator] Fan-out: Scraping {len(companies_to_scrape)} companies + Social platforms")

    # --- Step 2: Parallel Execution (Fan-out) ---
    # We collect coroutines into a list to execute them concurrently
    scrapers = []
    
    # 1. Career Page Scrapers (Limit to first 5)
    for co in companies_to_scrape[:5]:
        scrapers.append(scrape_company(co, profile, user_id))
    
    # 2. Platform Scrapers
    scrapers.append(scrape_linkedin(profile, user_id))
    scrapers.append(scrape_naukri(profile, user_id))

    # Run all coroutines concurrently
    # return_exceptions=True prevents one scraper failing from killing the whole batch
    results = await asyncio.gather(*scrapers, return_exceptions=True)

    print(f"[Orchestrator] Full pipeline complete for {user_id}")
    return results



# import asyncio
# from asyncio import tasks
# from agents.company_discovery import discover_companies
# from workers.celery_app import celery_app
# from workers.scrape_task import scrape_company_task, scrape_linkedin_task, scrape_naukri_task
# from celery import group, chord
# from db.session import get_db
# from db.model import Profile, Company
# async def run_full_pipeline_internal(user_id: str):
#     db = next(get_db())
#     profile_row = db.query(Profile).filter(Profile.user_id == user_id).first()
#     if not profile_row: return
    
#     profile = profile_row.to_dict()
    
#     # ... Discovery Logic remains the same ...
#     saved = db.query(Company).filter(Company.user_id == user_id, Company.is_active == True).all()
#     # (Extract companies logic here)

#     # Step 2: Parallel execution without Celery
#     # We use asyncio.gather to run them all at once
#     print(f"[Orchestrator] Starting background scrape for {user_id}")
    
#     tasks = []
#     for co in companies[:5]:
#         tasks.append(scrape_company_task(co, profile, user_id))
    
#     tasks.append(scrape_linkedin_task(profile, user_id))
#     tasks.append(scrape_naukri_task(profile, user_id))

#     # This waits for all of them to finish in the background
#     await asyncio.gather(*tasks)
#     print(f"[Orchestrator] All tasks finished for {user_id}")

# # async def run_full_pipeline(user_id: str):
# #     db = next(get_db())
# #     profile_row = db.query(Profile).filter(Profile.user_id == user_id).first()
# #     if not profile_row:
# #         raise ValueError(f"No profile for {user_id}")

# #     profile = profile_row.to_dict()

# #     # Step 1: Discover companies via agent (or use saved ones)
# #     saved = db.query(Company).filter(
# #         Company.user_id == user_id,
# #         Company.is_active == True
# #     ).all()

# #     if not saved:
# #         print(f"[Orchestrator] No saved companies — running discovery...")
# #         companies = await discover_companies(profile)
# #         for co in companies:
# #             db.add(Company(user_id=user_id, source="agent", **co))
# #         db.commit()
# #     else:
# #         companies = [{"name": c.name, "careers_url": c.careers_url,
# #                       "domain": c.domain, "tier": c.tier} for c in saved]

# #     print(f"[Orchestrator] Processing {len(companies)} companies + LinkedIn + Naukri")

# #     # Step 2: Fan out all sources in parallel
# #     company_tasks = [scrape_company_task.s(co, profile, user_id) for co in companies[:5]]
# #     linkedin_task = scrape_linkedin_task.s(profile, user_id)
# #     naukri_task = scrape_naukri_task.s(profile, user_id)
# #     job_group = group(*company_tasks, linkedin_task, naukri_task)
# #     result = job_group.apply_async()

# #     return {
# #         "task_group_id": str(result.id),
# #         "companies_count": len(companies),
# #         "sources": ["careers_pages", "linkedin", "naukri"]
# #     }