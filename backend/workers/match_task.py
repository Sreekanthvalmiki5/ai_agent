from celery import shared_task
from celery.utils.log import get_task_logger
import asyncio

logger = get_task_logger(__name__)

@shared_task(bind=True, max_retries=2)
def match_and_apply_task(self, job_dict: dict, profile: dict, user_id: str):
    from matcher.llm_scorer import score_job
    from agents.resume_tailor import tailor_application
    from browser.apply_engine import apply_to_job
    from db.session import get_db
    from db.model import JobApplication
    from datetime import datetime

    db = next(get_db())

    # Deduplicate
    existing = db.query(JobApplication).filter(
        JobApplication.apply_url == job_dict["apply_url"],
        JobApplication.user_id == user_id
    ).first()
    if existing:
        logger.info(f"[match] Skipping duplicate: {job_dict['title']} @ {job_dict['company']}")
        return

    job = JobApplication(
        user_id=user_id,
        company=job_dict["company"],
        title=job_dict["title"],
        location=job_dict.get("location", ""),
        apply_url=job_dict["apply_url"],
        description=job_dict.get("description", ""),
        source=job_dict.get("source", "unknown"),
        status="discovered",
        discovered_at=datetime.utcnow(),
    )
    db.add(job)
    db.commit()

    async def run():
        score_result = await score_job(job, profile)
        job.match_score = score_result.get("score", 0)

        min_score = profile.get("min_match_score", 0.65)
        if job.match_score < min_score or not score_result.get("should_apply", False):
            job.status = "skipped"
            db.commit()
            logger.info(f"[match] Skipped {job.title} (score={job.match_score:.2f})")
            return

        job.status = "matched"
        db.commit()
        logger.info(f"[match] Matched {job.title} @ {job.company} (score={job.match_score:.2f})")

        tailored = await tailor_application(job, profile)
        job.cover_letter = tailored.get("cover_letter", "")
        job.status = "tailored"
        db.commit()

        result = await apply_to_job(job, profile, tailored)
        job.status = result["status"]
        job.applied_at = datetime.utcnow() if result["status"] == "applied" else None
        job.confirmation_id = result.get("confirmation_id")
        db.commit()

        logger.info(f"[match] Final status: {job.status} for {job.title}")

    try:
        asyncio.run(run())
    except Exception as exc:
        job.status = "failed"
        db.commit()
        raise self.retry(exc=exc)