from agents.model_router import router, TaskType
from db.model import JobApplication
import json

TAILOR_PROMPT = """Tailor this candidate's application for the job. Respond ONLY as JSON.

Job: {title} at {company}
JD excerpt: {desc}

Candidate skills: {skills}
Experience: {exp} years

Return exactly:
{{"summary":"3 sentence ATS-optimized professional summary","cover_letter":"150 word cover letter","highlight_skills":["skill1","skill2","skill3","skill4","skill5"]}}"""

async def tailor_application(job: JobApplication, profile: dict) -> dict:
    prompt = TAILOR_PROMPT.format(
        title=job.title,
        company=job.company,
        desc=(job.description or "")[:800],
        skills=", ".join(profile.get("skills", [])),
        exp=profile.get("experience_years", 0),
    )
    # Always frontier for quality
    return await router.complete_json(TaskType.RESUME_TAILOR, prompt, max_tokens=1500)