"""
Chase Dev Associate — FastAPI backend
REST + SSE streaming with graceful max-iterations handling.
"""

import os
import json
import asyncio
import traceback
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, AIMessage

from core_agent import build_agent

# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(title="Chase Dev Associate API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

sessions: dict[str, list] = {}
_agent = None

def get_agent():
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent

# ─── Models ───────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"

class ClearRequest(BaseModel):
    session_id: str = "default"

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _normalize_output(output) -> str:
    """Ensure output is always a plain string regardless of agent return type."""
    if isinstance(output, list):
        return " ".join(
            item.get("text", str(item)) if isinstance(item, dict) else str(item)
            for item in output
        )
    if not isinstance(output, str):
        return str(output)
    return output


def _is_max_iter_stop(result: dict) -> bool:
    """
    Detect whether the agent stopped due to max_iterations rather than finishing.
    LangChain sets output to a string like 'Agent stopped due to max iterations.'
    when early_stopping_method='generate' produces no real content,
    or it may return the last partial thought.
    """
    output = _normalize_output(result.get("output", ""))
    low = output.lower().strip()
    return (
        "agent stopped due to max iterations" in low
        or low == ""
        or (len(output) < 80 and "stopped" in low)
    )


def _build_continuation_message(steps: list) -> str:
    """
    When max iterations hit, build a helpful summary from intermediate steps
    so the user gets value from what WAS completed.
    """
    files_written = []
    tools_used    = []
    for action, observation in steps:
        tool = getattr(action, "tool", "")
        if tool == "write_code_file":
            inp = getattr(action, "tool_input", {})
            path = inp.get("relative_path", "") if isinstance(inp, dict) else str(inp)
            if path:
                files_written.append(path)
        tools_used.append(tool)

    parts = [
        "⚠️ **Generation paused** — the task is large and reached the processing limit mid-way.",
        "",
    ]

    if files_written:
        parts.append(f"**✅ Files written so far ({len(files_written)}):**")
        for f in files_written:
            parts.append(f"  • `{f}`")
        parts.append("")

    parts += [
        "**To continue**, send one of these follow-up messages:",
        "  • `Continue — generate the remaining files`",
        "  • `Continue — generate the unit tests`",
        "  • `Continue — generate the DAO and exception handling`",
        "",
        "DEV will pick up exactly where it left off.",
    ]
    return "\n".join(parts)

# ─── Streaming endpoint ───────────────────────────────────────────────────────

@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    history = sessions.get(req.session_id, [])

    async def event_generator():
        try:
            agent = get_agent()
            loop  = asyncio.get_event_loop()

            def run_agent():
                return agent.invoke({
                    "input": req.message,
                    "chat_history": history,
                })

            result = await loop.run_in_executor(None, run_agent)

            steps  = result.get("intermediate_steps", [])
            output = _normalize_output(result.get("output", ""))

            # ── Stream tool-use events ────────────────────────────────────
            for action, observation in steps:
                tool_name  = getattr(action, "tool", "tool")
                tool_input = getattr(action, "tool_input", {})
                preview = (
                    json.dumps(tool_input)[:140]
                    if isinstance(tool_input, dict)
                    else str(tool_input)[:140]
                )
                msg = f"🔧 **{tool_name}**  →  `{preview}`"
                yield f"data: {json.dumps({'type': 'tool', 'data': msg})}\n\n"
                await asyncio.sleep(0.04)

            # ── Detect max-iterations stop and replace with helpful message ─
            if _is_max_iter_stop(result):
                output = _build_continuation_message(steps)
                yield f"data: {json.dumps({'type': 'warning', 'data': ''})}\n\n"

            # ── Stream the final output word-by-word ──────────────────────
            words = output.split(" ")
            for i, word in enumerate(words):
                chunk = word + (" " if i < len(words) - 1 else "")
                yield f"data: {json.dumps({'type': 'token', 'data': chunk})}\n\n"
                await asyncio.sleep(0.008)

            # ── Persist history ───────────────────────────────────────────
            history.append(HumanMessage(content=req.message))
            history.append(AIMessage(content=output))
            sessions[req.session_id] = history[-20:]

            yield f"data: {json.dumps({'type': 'done', 'data': ''})}\n\n"

        except Exception as e:
            tb  = traceback.format_exc()
            err = str(e)

            # Friendly message for known LangChain iteration error
            if "max iterations" in err.lower() or "agent stopped" in err.lower():
                friendly = _build_continuation_message(
                    sessions.get(req.session_id + "_steps", [])
                )
                yield f"data: {json.dumps({'type': 'warning', 'data': ''})}\n\n"
                for word in friendly.split(" "):
                    yield f"data: {json.dumps({'type': 'token', 'data': word+' '})}\n\n"
                    await asyncio.sleep(0.008)
                yield f"data: {json.dumps({'type': 'done', 'data': ''})}\n\n"
            else:
                # Genuine unexpected error
                yield f"data: {json.dumps({'type': 'error', 'data': f'Error: {err}'})}\n\n"
                print(f"[CDA ERROR]\n{tb}")

    return StreamingResponse(event_generator(), media_type="text/event-stream")

# ─── Sync endpoint (CLI) ──────────────────────────────────────────────────────

@app.post("/chat")
async def chat_sync(req: ChatRequest):
    history = sessions.get(req.session_id, [])
    try:
        agent  = get_agent()
        result = agent.invoke({"input": req.message, "chat_history": history})
        steps  = result.get("intermediate_steps", [])
        output = _normalize_output(result.get("output", ""))

        if _is_max_iter_stop(result):
            output = _build_continuation_message(steps)

        tool_calls = [
            {
                "tool":           getattr(a, "tool", "?"),
                "input":          str(getattr(a, "tool_input", ""))[:200],
                "result_preview": str(obs)[:300],
            }
            for a, obs in steps
        ]

        history.append(HumanMessage(content=req.message))
        history.append(AIMessage(content=output))
        sessions[req.session_id] = history[-20:]
        return {"output": output, "tool_calls": tool_calls}
    except Exception as e:
        err = str(e)
        if "max iterations" in err.lower() or "agent stopped" in err.lower():
            return {"output": _build_continuation_message([]), "tool_calls": []}
        raise HTTPException(status_code=500, detail=err)

# ─── Utility endpoints ────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "agent": "Chase Dev Associate v1.0"}

@app.post("/clear")
async def clear_session(req: ClearRequest):
    sessions.pop(req.session_id, None)
    return {"cleared": req.session_id}

@app.get("/files")
async def list_files():
    output_dir = Path(os.environ.get("OUTPUT_DIR", "./generated_code"))
    if not output_dir.exists():
        return {"files": []}
    files = [
        {"path": str(f.relative_to(output_dir)), "size": f.stat().st_size, "modified": f.stat().st_mtime}
        for f in sorted(output_dir.rglob("*")) if f.is_file()
    ]
    return {"files": files, "output_dir": str(output_dir.resolve())}

@app.get("/files/read")
async def read_file(path: str):
    output_dir = Path(os.environ.get("OUTPUT_DIR", "./generated_code"))
    target = (output_dir / path).resolve()
    if not str(target).startswith(str(output_dir.resolve())):
        raise HTTPException(status_code=403, detail="Access denied")
    if not target.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return {"path": path, "content": target.read_text(encoding="utf-8")}

@app.get("/sessions")
async def list_sessions():
    return {"sessions": list(sessions.keys())}

# ─── Serve Web UI ─────────────────────────────────────────────────────────────

frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
