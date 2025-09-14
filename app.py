from fastapi import FastAPI, Depends, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from .database import Base, engine, get_db
from . import models
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY", "changeme-secret-key")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "")

app = FastAPI(title="Me-API Playground", version="1.0.0")

allow_list = [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()] if CORS_ORIGINS else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

class LinkOut(BaseModel):
    github: Optional[str] = None
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None

class ProfileIn(BaseModel):
    name: str
    email: str
    education: Optional[str] = None
    links: Optional[LinkOut] = None

class ProfileOut(ProfileIn):
    id: int

class SkillOut(BaseModel):
    id: int
    name: str

class ProjectIn(BaseModel):
    title: str
    description: Optional[str] = None
    link: Optional[str] = None
    skills: List[str] = Field(default_factory=list)

class ProjectOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    link: Optional[str] = None
    skills: List[str] = []

class WorkIn(BaseModel):
    company: str
    role: str
    duration: Optional[str] = None
    description: Optional[str] = None

class WorkOut(WorkIn):
    id: int

def require_api_key(x_api_key: Optional[str] = Header(None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return True

def to_profile_out(p: models.Profile) -> ProfileOut:
    return ProfileOut(
        id=p.id,
        name=p.name,
        email=p.email,
        education=p.education,
        links=LinkOut(github=p.github, linkedin=p.linkedin, portfolio=p.portfolio)
    )

def to_project_out(pr: models.Project) -> ProjectOut:
    return ProjectOut(
        id=pr.id,
        title=pr.title,
        description=pr.description,
        link=pr.link,
        skills=[s.name for s in pr.skills]
    )

def to_work_out(w: models.Work) -> WorkOut:
    return WorkOut(
        id=w.id, company=w.company, role=w.role, duration=w.duration, description=w.description
    )

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/profile", response_model=ProfileOut)
def get_profile(db: Session = Depends(get_db)):
    p = db.query(models.Profile).order_by(models.Profile.id.asc()).first()
    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")
    return to_profile_out(p)

@app.put("/profile", response_model=ProfileOut, dependencies=[Depends(require_api_key)])
def upsert_profile(payload: ProfileIn, db: Session = Depends(get_db)):
    p = db.query(models.Profile).order_by(models.Profile.id.asc()).first()
    if not p:
        p = models.Profile(name=payload.name, email=payload.email)
    p.name = payload.name
    p.email = payload.email
    p.education = payload.education
    if payload.links:
        p.github = payload.links.github
        p.linkedin = payload.links.linkedin
        p.portfolio = payload.links.portfolio
    db.add(p)
    db.commit()
    db.refresh(p)
    return to_profile_out(p)

@app.get("/projects", response_model=List[ProjectOut])
def list_projects(skill: Optional[str] = Query(None), db: Session = Depends(get_db)):
    q = db.query(models.Project)
    if skill:
        q = q.join(models.project_skills).join(models.Skill).filter(models.Skill.name.ilike(f"%{skill}%"))
    return [to_project_out(p) for p in q.all()]

@app.post("/projects", response_model=ProjectOut, dependencies=[Depends(require_api_key)])
def create_project(payload: ProjectIn, db: Session = Depends(get_db)):
    proj = models.Project(title=payload.title, description=payload.description, link=payload.link)
    skills = []
    for sname in payload.skills:
        s = db.query(models.Skill).filter(models.Skill.name.ilike(sname)).first()
        if not s:
            s = models.Skill(name=sname.strip())
            db.add(s)
            db.flush()
        skills.append(s)
    proj.skills = skills
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return to_project_out(proj)

@app.get("/skills/top", response_model=List[SkillOut])
def skills_top(limit: int = 10, db: Session = Depends(get_db)):
    rows = (
        db.query(models.Skill.id, models.Skill.name, func.count(models.project_skills.c.project_id).label("cnt"))
        .join(models.project_skills, models.Skill.id == models.project_skills.c.skill_id)
        .group_by(models.Skill.id)
        .order_by(func.count(models.project_skills.c.project_id).desc())
        .limit(limit)
        .all()
    )
    return [SkillOut(id=r[0], name=r[1]) for r in rows]

@app.get("/search")
def search(q: str, db: Session = Depends(get_db)):
    q_lower = f"%{q.lower()}%"
    projects = (
        db.query(models.Project)
        .filter(
            (models.Project.title.ilike(q_lower)) |
            (models.Project.description.ilike(q_lower)) |
            (models.Project.link.ilike(q_lower))
        ).all()
    )
    skill_matches = db.query(models.Skill).filter(models.Skill.name.ilike(q_lower)).all()
    return {
        "projects": [to_project_out(p) for p in projects],
        "skills": [{"id": s.id, "name": s.name} for s in skill_matches],
    }

@app.get("/work", response_model=List[WorkOut])
def list_work(db: Session = Depends(get_db)):
    jobs = db.query(models.Work).all()
    return [to_work_out(w) for w in jobs]

@app.post("/work", response_model=WorkOut, dependencies=[Depends(require_api_key)])
def create_work(payload: WorkIn, db: Session = Depends(get_db)):
    w = models.Work(company=payload.company, role=payload.role, duration=payload.duration, description=payload.description)
    db.add(w)
    db.commit()
    db.refresh(w)
    return to_work_out(w)
