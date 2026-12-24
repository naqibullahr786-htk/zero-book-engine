import os, uuid
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
from app.discovery import discover

app = FastAPI(title="ZERO BOOK ENGINE API", version="0.4.0")
origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])

# Demonstration-only memory store; use a database before production.
projects = {}

class ProjectIn(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    topic: str = Field(min_length=3, max_length=1000)
    language: str = "ps"
    target_pages: int = Field(default=150, ge=10, le=200)
    audience: str = "General readers"

class ApprovalIn(BaseModel):
    approved: bool
    reviewer_note: Optional[str] = ""

@app.get("/health")
def health():
    return {"status": "ok", "version": "0.4.0", "note": "Starter API; not production-hardened"}

@app.get("/discover")
async def discovery(q: str, limit: int = 10):
    if len(q.strip()) < 2:
        raise HTTPException(400, "Search query must contain at least 2 characters")
    return await discover(q.strip(), limit)

@app.post("/projects")
def create_project(data: ProjectIn):
    pid = str(uuid.uuid4())[:8]
    project = data.model_dump()
    project.update({"id": pid, "status": "draft", "approval": "pending", "chapters": []})
    projects[pid] = project
    return project

@app.get("/projects")
def list_projects():
    return list(projects.values())

@app.get("/projects/{pid}")
def get_project(pid: str):
    if pid not in projects:
        raise HTTPException(404, "Project not found")
    return projects[pid]

@app.post("/projects/{pid}/draft")
async def draft_project(pid: str):
    if pid not in projects:
        raise HTTPException(404, "Project not found")
    base = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
    prompt = (
        "Create a careful, evidence-aware book outline. Do not invent references. "
        "Return a concise numbered chapter outline in the requested language.\\n"
        f"Title: {projects[pid]['title']}\\nTopic: {projects[pid]['topic']}\\n"
        f"Language code: {projects[pid]['language']}\\nAudience: {projects[pid]['audience']}\\n"
        f"Target pages: {projects[pid]['target_pages']}"
    )
    try:
        async with httpx.AsyncClient(timeout=180) as client:
            r = await client.post(f"{base}/api/generate", json={"model": model, "prompt": prompt, "stream": False})
            r.raise_for_status()
            answer = r.json().get("response", "")
    except Exception as exc:
        raise HTTPException(503, f"AI service unavailable. Configure a reachable Ollama service. Details: {exc}")
    projects[pid]["chapters"] = [line.strip() for line in answer.splitlines() if line.strip()]
    projects[pid]["status"] = "outline_ready"
    return projects[pid]

@app.post("/projects/{pid}/approval")
def approve(pid: str, data: ApprovalIn):
    if pid not in projects:
        raise HTTPException(404, "Project not found")
    projects[pid]["approval"] = "approved" if data.approved else "changes_requested"
    projects[pid]["reviewer_note"] = data.reviewer_note
    projects[pid]["status"] = "approved" if data.approved else "needs_revision"
    return projects[pid]
