from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.session import get_db
from db.model import Company
from pydantic import BaseModel

router = APIRouter()

class CompanyIn(BaseModel):
    name: str
    careers_url: str
    domain: str
    tier: str = "product"
    user_id: str

@router.get("/{user_id}")
def list_companies(user_id: str, db: Session = Depends(get_db)):
    return db.query(Company).filter(Company.user_id == user_id).all()

@router.post("/")
def add_company(body: CompanyIn, db: Session = Depends(get_db)):
    co = Company(**body.model_dump())
    db.add(co)
    db.commit()
    return co

@router.delete("/{company_id}")
def remove_company(company_id: int, db: Session = Depends(get_db)):
    co = db.query(Company).filter(Company.id == company_id).first()
    if co:
        db.delete(co)
        db.commit()
    return {"deleted": company_id}