"""Fullhouse, the web app of the overbooking study. Run: python app.py  (then open http://127.0.0.1:8000)

web/ is a static page that does all planning in the browser, so a hotel's own numbers never leave the device. This server only
delivers those files and answers questions about the study through the tool-calling agent (POST /api/ask).
"""
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

app = FastAPI(title="Fullhouse", docs_url=None, redoc_url=None, openapi_url=None)
_agent = None


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=300)


@app.middleware("http")
async def headers(request, call_next):
    r = await call_next(request)
    r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Cache-Control"] = "no-cache"
    return r


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/ask")
async def ask(q: Question):
    global _agent
    if _agent is None:
        from hotel_agent.agent import Agent  # slow import, only needed for questions

        _agent = Agent()
    out = await run_in_threadpool(_agent.ask, q.question)
    return {k: out[k] for k in ("answer", "tool_calls", "backend", "seconds")}


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")

if __name__ == "__main__":
    import threading
    import webbrowser

    import uvicorn

    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, webbrowser.open, [f"http://127.0.0.1:{port}"]).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
