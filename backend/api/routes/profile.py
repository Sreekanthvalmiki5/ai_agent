from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from db.session import get_db
from db.model import Profile
import shutil, os, json

router = APIRouter()
UPLOAD_DIR = "uploads"
os.makedirs(f"{UPLOAD_DIR}/resumes", exist_ok=True)
os.makedirs(f"{UPLOAD_DIR}/photos",  exist_ok=True)

@router.post("/setup")
async def setup_profile(
    profile_data: str = Form(...),     # JSON string of profile fields
    resume: UploadFile = File(...),    # PDF resume
    photo: UploadFile = File(None),    # Optional profile photo
    db: Session = Depends(get_db)
):
    data = json.loads(profile_data)
    user_id = data.get("user_id", "default")

    # Save resume
    resume_path = f"{UPLOAD_DIR}/resumes/{user_id}_{resume.filename}"
    with open(resume_path, "wb") as f:
        shutil.copyfileobj(resume.file, f)

    # Save photo if provided
    photo_path = None
    if photo:
        photo_path = f"{UPLOAD_DIR}/photos/{user_id}_{photo.filename}"
        with open(photo_path, "wb") as f:
            shutil.copyfileobj(photo.file, f)

    # Save/update profile in DB
    existing = db.query(Profile).filter(Profile.user_id == user_id).first()
    if existing:
        existing.name = data["name"]
        existing.email = data["email"]
        existing.phone = data["phone"]
        existing.skills = json.dumps(data.get("skills", []))
        existing.target_roles = json.dumps(data.get("target_roles", []))
        existing.experience_years = data.get("experience_years", 0)
        existing.resume_path = resume_path
        existing.photo_path = photo_path
    else:
        profile = Profile(
            user_id=user_id,
            name=data["name"],
            email=data["email"],
            phone=data["phone"],
            skills=json.dumps(data.get("skills", [])),
            target_roles=json.dumps(data.get("target_roles", [])),
            experience_years=data.get("experience_years", 0),
            resume_path=resume_path,
            photo_path=photo_path,
        )
        db.add(profile)

    db.commit()
    return {"status": "ok", "user_id": user_id, "resume_path": resume_path}


@router.get("/{user_id}")
def get_profile(user_id: str, db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    if not profile:
        raise HTTPException(404, "Profile not found")