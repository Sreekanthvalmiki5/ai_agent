from sqlalchemy import Column, String, Integer, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()

class Profile(Base):
    __tablename__ = "profiles"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, unique=True, index=True)
    name = Column(String)
    email = Column(String)
    phone = Column(String)
    skills = Column(Text)            # JSON string
    target_roles = Column(Text)      # JSON string
    experience_years = Column(Integer, default=0)
    resume_path = Column(String)
    photo_path = Column(String)
    min_match_score = Column(Float, default=0.72)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "skills": json.loads(self.skills or "[]"),
            "target_roles": json.loads(self.target_roles or "[]"),
            "experience_years": self.experience_years,
            "resume_path": self.resume_path,
            "photo_path": self.photo_path,
            "min_match_score": self.min_match_score,
        }

class Company(Base):
    __tablename__ = "companies"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, index=True)
    name = Column(String)
    careers_url = Column(String)
    domain = Column(String)
    tier = Column(String, default="product")   # product | service | startup
    is_active = Column(Boolean, default=True)
    source = Column(String, default="agent")   # agent | manual

class JobApplication(Base):
    __tablename__ = "job_applications"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, index=True)
    company = Column(String)
    title = Column(String)
    location = Column(String)
    apply_url = Column(String)
    match_score = Column(Float)
    status = Column(String, default="discovered")  # discovered|matched|applied|failed|skipped
    source = Column(String)    # careers_page | naukri | linkedin
    discovered_at = Column(DateTime, default=datetime.utcnow)
    applied_at = Column(DateTime)
    confirmation_id = Column(String)
    description  = Column(Text)
    cover_letter = Column(Text)