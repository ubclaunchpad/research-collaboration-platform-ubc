import subprocess
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from app import drafts
from app.auth import CurrentUser, get_current_user
from app.db.profiles import get_profile, save_profile
from app.db.researchers import get_researcher
from app.search import qmd_search

app = FastAPI()

User = Annotated[CurrentUser, Depends(get_current_user)]


class Profile(BaseModel):
    full_name: str | None = Field(None, examples=["Jordan Lee"])
    program: str | None = Field(None, examples=["Computer Science"])
    year: int | None = Field(None, ge=1, le=7, examples=[3])
    interests: list[str] = Field([], examples=[["human-computer interaction"]])
    skills: list[str] = Field([], examples=[["Python", "Figma"]])
    looking_for: list[Literal["URA", "RA", "directed_studies"]] = Field(
        [], examples=[["URA", "directed_studies"]]
    )


class Paper(BaseModel):
    title: str
    year: int | None
    doi: str | None


class Match(BaseModel):
    researcher_id: str = Field(examples=["4"])
    full_name: str = Field(examples=["Joanna McGrenere"])
    department: str | None = Field(examples=["Computer Science"])
    score: float = Field(examples=[1.0])
    why: str = Field(examples=["Shares your interest in accessibility."])
    topics: list[str] = Field(examples=[["Usability and User Interface Design"]])
    labs: list[str] = Field([], examples=[["Human-Computer Interaction"]])
    # evidence for the result card, from qmd_search.evidence()
    shared_topics: list[str] = Field([], examples=[["accessibility"]])
    related_papers: list[Paper] = []  # newest first, up to 3
    related_paper_count: int = 0


class Researcher(BaseModel):
    researcher_id: str
    full_name: str
    title: str | None
    department: str | None
    email: str | None  # UBC work email from the faculty listing
    profile_url: str | None  # UBC profile page, link only
    topics: list[str]
    recent_papers: list[Paper]
    labs: list[str]


class DraftRequest(BaseModel):
    researcher_id: str = Field(examples=["4"])


class Draft(BaseModel):
    to: str | None = Field(examples=["jmcg@cs.ubc.ca"])  # prof's UBC work email
    subject: str
    body: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/me")
def me(user: User) -> dict[str, str | None]:
    return {"id": user.id, "email": user.email}


@app.get("/me/profile")
def read_my_profile(user: User) -> Profile:
    """The logged-in student's profile, empty if they haven't made one."""
    return Profile(**(get_profile(user.id) or {}))


@app.put("/me/profile")
def update_my_profile(user: User, profile: Profile) -> Profile:
    save_profile(user.id, profile.model_dump())
    return profile


@app.post("/search")
def search_matches(user: User) -> list[Match]:
    """Up to 10 professors for the logged-in student's saved profile."""
    profile = Profile(**(get_profile(user.id) or {}))
    if not (profile.interests or profile.skills):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Add interests or skills to your profile first"
        )
    try:
        hits = qmd_search.search(profile.model_dump(), limit=10)
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Search is not available right now"
        ) from exc
    matches = []
    for hit in hits:
        prof = get_researcher(hit["researcher_id"])
        if prof:
            matches.append(
                Match(
                    **hit,
                    full_name=prof["full_name"],
                    department=prof.get("department"),
                    topics=(prof.get("topics") or [])[:5],
                    labs=prof.get("research_groups") or [],
                    **qmd_search.evidence(profile.model_dump(), prof),
                )
            )
    return matches


@app.get("/researchers/{researcher_id}")
def read_researcher(researcher_id: str, user: User) -> Researcher:
    """One professor. Facts only: no bio or other text from UBC pages."""
    prof = get_researcher(researcher_id)
    if prof is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Professor not found")
    papers = sorted(
        prof.get("papers") or [], key=lambda p: p.get("year") or 0, reverse=True
    )
    return Researcher(
        researcher_id=researcher_id,
        full_name=prof["full_name"],
        title=prof.get("title"),
        department=prof.get("department"),
        email=prof.get("email"),
        profile_url=prof.get("profile_url"),
        topics=prof.get("topics") or [],
        recent_papers=[
            Paper(**{k: p.get(k) for k in ("title", "year", "doi")}) for p in papers[:5]
        ],
        labs=prof.get("research_groups") or [],
    )


@app.post("/drafts")
def create_draft(user: User, req: DraftRequest) -> Draft:
    """An editable first email to one prof. Never sent, and not saved for the demo."""
    prof = get_researcher(req.researcher_id)
    if prof is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Professor not found")
    profile = Profile(**(get_profile(user.id) or {}))
    return Draft(**drafts.generate(profile.model_dump(), prof))
