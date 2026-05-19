from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from db.session import get_db
from db.model import JobApplication
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

router = APIRouter()


# ─── Response schemas ────────────────────────────────────────────────────────

class JobOut(BaseModel):
    id: int
    user_id: str
    company: str
    title: str
    location: str
    apply_url: str
    match_score: Optional[float]
    status: str
    source: str
    description: Optional[str]
    cover_letter: Optional[str]
    confirmation_id: Optional[str]
    discovered_at: datetime
    applied_at: Optional[datetime]

    class Config:
        from_attributes = True


class JobStats(BaseModel):
    total: int
    discovered: int
    matched: int
    tailored: int
    applied: int
    failed: int
    skipped: int
    by_source: dict[str, int]
    by_company: list[dict]          # top 10 companies
    avg_match_score: Optional[float]
    applied_today: int


class StatusUpdateIn(BaseModel):
    status: str                     # manual override from frontend
    note: Optional[str] = None


# ─── List / filter jobs ───────────────────────────────────────────────────────

@router.get("/{user_id}", response_model=list[JobOut])
def list_jobs(
    user_id: str,
    status:  Optional[str] = Query(None, description="Filter by status"),
    source:  Optional[str] = Query(None, description="careers_page|linkedin|naukri"),
    search:  Optional[str] = Query(None, description="Search title or company"),
    min_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit:   int = Query(100, le=500),
    offset:  int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(JobApplication).filter(JobApplication.user_id == user_id)

    if status:
        # Support comma-separated: ?status=applied,matched
        statuses = [s.strip() for s in status.split(",")]
        q = q.filter(JobApplication.status.in_(statuses))

    if source:
        q = q.filter(JobApplication.source == source)

    if search:
        pattern = f"%{search.lower()}%"
        q = q.filter(
            func.lower(JobApplication.title).like(pattern)
            | func.lower(JobApplication.company).like(pattern)
        )

    if min_score is not None:
        q = q.filter(JobApplication.match_score >= min_score)

    return (
        q.order_by(desc(JobApplication.discovered_at))
         .offset(offset)
         .limit(limit)
         .all()
    )


# ─── Single job detail ────────────────────────────────────────────────────────

@router.get("/{user_id}/{job_id}", response_model=JobOut)
def get_job(user_id: str, job_id: int, db: Session = Depends(get_db)):
    job = (
        db.query(JobApplication)
          .filter(JobApplication.id == job_id, JobApplication.user_id == user_id)
          .first()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


# ─── Stats for dashboard ──────────────────────────────────────────────────────

@router.get("/{user_id}/stats/summary", response_model=JobStats)
def get_stats(user_id: str, db: Session = Depends(get_db)):
    all_jobs = db.query(JobApplication).filter(JobApplication.user_id == user_id).all()

    if not all_jobs:
        return JobStats(
            total=0, discovered=0, matched=0, tailored=0,
            applied=0, failed=0, skipped=0,
            by_source={}, by_company=[],
            avg_match_score=None, applied_today=0,
        )

    # Status counts
    status_counts: dict[str, int] = {}
    for j in all_jobs:
        status_counts[j.status] = status_counts.get(j.status, 0) + 1

    # By source
    source_counts: dict[str, int] = {}
    for j in all_jobs:
        source_counts[j.source] = source_counts.get(j.source, 0) + 1

    # Top 10 companies with most matches
    company_map: dict[str, int] = {}
    for j in all_jobs:
        if j.status in ("matched", "applied", "tailored"):
            company_map[j.company] = company_map.get(j.company, 0) + 1
    top_companies = sorted(company_map.items(), key=lambda x: x[1], reverse=True)[:10]

    # Average match score (only scored jobs)
    scored = [j.match_score for j in all_jobs if j.match_score is not None]
    avg_score = round(sum(scored) / len(scored), 3) if scored else None

    # Applied today
    today = datetime.utcnow().date()
    applied_today = sum(
        1 for j in all_jobs
        if j.status == "applied" and j.applied_at and j.applied_at.date() == today
    )

    return JobStats(
        total=len(all_jobs),
        discovered=status_counts.get("discovered", 0),
        matched=status_counts.get("matched", 0),
        tailored=status_counts.get("tailored", 0),
        applied=status_counts.get("applied", 0),
        failed=status_counts.get("failed", 0),
        skipped=status_counts.get("skipped", 0),
        by_source=source_counts,
        by_company=[{"company": c, "count": n} for c, n in top_companies],
        avg_match_score=avg_score,
        applied_today=applied_today,
    )


# ─── Manual status override (from frontend) ──────────────────────────────────

@router.patch("/{user_id}/{job_id}/status")
def update_status(
    user_id: str,
    job_id: int,
    body: StatusUpdateIn,
    db: Session = Depends(get_db),
):
    valid_statuses = {"discovered", "matched", "tailored", "applied", "failed", "skipped", "withdrawn"}
    if body.status not in valid_statuses:
        raise HTTPException(400, f"Invalid status. Must be one of: {valid_statuses}")

    job = (
        db.query(JobApplication)
          .filter(JobApplication.id == job_id, JobApplication.user_id == user_id)
          .first()
    )
    if not job:
        raise HTTPException(404, "Job not found")

    job.status = body.status
    if body.status == "applied" and not job.applied_at:
        job.applied_at = datetime.utcnow()
    db.commit()
    return {"id": job_id, "status": job.status}


# ─── Delete a job record ──────────────────────────────────────────────────────

@router.delete("/{user_id}/{job_id}")
def delete_job(user_id: str, job_id: int, db: Session = Depends(get_db)):
    job = (
        db.query(JobApplication)
          .filter(JobApplication.id == job_id, JobApplication.user_id == user_id)
          .first()
    )
    if not job:
        raise HTTPException(404, "Job not found")
    db.delete(job)
    db.commit()
    return {"deleted": job_id}


# ─── Retry failed applications ────────────────────────────────────────────────

@router.post("/{user_id}/{job_id}/retry")
def retry_job(user_id: str, job_id: int, db: Session = Depends(get_db)):
    job = (
        db.query(JobApplication)
          .filter(JobApplication.id == job_id, JobApplication.user_id == user_id)
          .first()
    )
    if not job:
        raise HTTPException(404, "Job not found")
    if job.status not in ("failed", "skipped"):
        raise HTTPException(400, "Only failed or skipped jobs can be retried")

    from workers.match_task import match_and_apply_task
    from db.models import Profile

    profile_row = db.query(Profile).filter(Profile.user_id == user_id).first()
    if not profile_row:
        raise HTTPException(404, "Profile not found")

    job.status = "discovered"   # reset so worker re-processes it
    db.commit()

    match_and_apply_task.delay(
        {
            "id": job.id,
            "company": job.company,
            "title": job.title,
            "location": job.location,
            "apply_url": job.apply_url,
            "description": job.description or "",
            "source": job.source,
        },
        profile_row.to_dict(),
        user_id,
    )
    return {"queued": job_id, "status": "discovered"}