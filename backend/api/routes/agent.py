from fastapi import APIRouter, BackgroundTasks
from agents.orchestrator import run_full_pipeline
import asyncio

router = APIRouter()

@router.post("/start/{user_id}")
async def start_agent(user_id: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(asyncio.run, run_full_pipeline(user_id))
    return {"status": "started", "user_id": user_id}

@router.get("/jobs/{user_id}")
async def get_jobs(user_id: str, status: str = None):
    from db.session import get_db
    from db.model import JobApplication
    db = next(get_db())
    q = db.query(JobApplication).filter(JobApplication.user_id == user_id)
    if status:
        q = q.filter(JobApplication.status == status)
    return q.order_by(JobApplication.discovered_at.desc()).limit(100).all()