import json
from agents.model_router import router, TaskType

DISCOVER_PROMPT = """You are a job search assistant for India. Given a candidate profile, generate exactly 50 top companies in India (Hyderabad, Bangalore, Chennai, Pune, Mumbai) that hire for their skills.

Return ONLY a valid JSON array. No markdown, no explanation, nothing else.
Each item: {{"name":"...","careers_url":"...","domain":"...","tier":"product|service|startup"}}

Profile skills: {skills}
Experience: {exp} years
Target roles: {roles}

Use real, working careers page URLs filtered for India where possible.
Examples of careers URL patterns:
- Google: https://careers.google.com/jobs/results/?location=India
- Microsoft: https://jobs.microsoft.com/en-us/search?lc=India  
- Amazon: https://www.amazon.jobs/en/search?location=India
- Infosys: https://career.infosys.com/joblist
- TCS: https://ibegin.tcs.com/iBegin/
"""

async def discover_companies(profile: dict) -> list[dict]:
    prompt = DISCOVER_PROMPT.format(
        skills=", ".join(profile.get("skills", [])),
        exp=profile.get("experience_years", 0),
        roles=", ".join(profile.get("target_roles", []))
    )
    result = await router.complete_json(TaskType.COMPANY_DISCOVER, prompt, max_tokens=4000)
    if isinstance(result, list):
        return result
    raise ValueError("Discovery returned non-list")