from agents.model_router import router, TaskType
from db.models import JobApplication
import json

SCORE_PROMPT = """Score this job fit. Respond ONLY as JSON, no other text.

Candidate:
- Skills: {skills}
- Experience: {exp} years  
- Target roles: {roles}

Job: {title} at {company} ({location})
Description excerpt: {desc}

Return exactly: {{"score":0.0,"should_apply":true,"reasons":["...","...","..."],"title_to_use":"..."}}
score is 0.0 to 1.0. should_apply is true if score >= 0.65."""

async def score_job(job: JobApplication, profile: dict) -> dict:
    prompt = SCORE_PROMPT.format(
        skills=", ".join(profile.get("skills", [])),
        exp=profile.get("experience_years", 0),
        roles=", ".join(profile.get("target_roles", [])),
        title=job.title,
        company=job.company,
        location=job.location,
        desc=(job.description or "")[:600]
    )
    return await router.complete_json(TaskType.JOB_SCORE, prompt)