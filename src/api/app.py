"""
AI Agent Orchestrator - FastAPI Backend
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uuid
from concurrent.futures import ThreadPoolExecutor

from src.agents.orchestrator import Orchestrator
from src.memory.memory_manager import MemoryManager
from src.utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="AI Agent Orchestrator API",
    description="Multi-agent orchestration with planner, specialists, memory and reflection",
    version="1.0.0"
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

memory_store = MemoryManager()
executor = ThreadPoolExecutor(max_workers=4)
jobs: dict = {}


class RunRequest(BaseModel):
    task: str
    session_id: Optional[str] = None
    context: Optional[str] = None
    reflect: Optional[bool] = True


class RunResponse(BaseModel):
    job_id: str
    session_id: str
    status: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "AI Agent Orchestrator"}


@app.post("/run", response_model=RunResponse)
async def run_async(request: RunRequest, background_tasks: BackgroundTasks):
    """Start an async orchestration job."""
    job_id = str(uuid.uuid4())
    session_id = request.session_id or str(uuid.uuid4())
    jobs[job_id] = {"status": "running", "result": None, "error": None}

    def execute():
        try:
            orch = Orchestrator(session_id=session_id)
            result = orch.run(request.task, context=request.context, reflect=request.reflect)
            jobs[job_id] = {"status": "complete", "result": result, "error": None}
        except Exception as e:
            jobs[job_id] = {"status": "failed", "result": None, "error": str(e)}
            logger.error(f"Job {job_id} failed: {e}")

    background_tasks.add_task(lambda: executor.submit(execute))
    return RunResponse(job_id=job_id, session_id=session_id, status="running")


@app.get("/run/{job_id}")
def get_run(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_id": job_id, **jobs[job_id]}


@app.post("/run/sync")
def run_sync(request: RunRequest):
    """Synchronous run — use for simple/fast tasks only."""
    session_id = request.session_id or str(uuid.uuid4())
    orch = Orchestrator(session_id=session_id)
    result = orch.run(request.task, context=request.context, reflect=False)
    return result


@app.get("/sessions")
def list_sessions(limit: int = 20):
    return memory_store.list_sessions(limit=limit)


@app.get("/sessions/{session_id}/history")
def get_session_history(session_id: str, limit: int = 20):
    return memory_store.get_session_history(session_id, limit=limit)


@app.delete("/sessions/{session_id}")
def clear_session(session_id: str):
    memory_store.clear_session(session_id)
    return {"message": f"Session {session_id} cleared"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api.app:app", host="0.0.0.0", port=8002, reload=True)
