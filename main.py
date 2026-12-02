
import os
import logging

from dotenv import load_dotenv
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# --------------------------------------------------
# Load environment variables BEFORE importing the agent
# --------------------------------------------------

load_dotenv()

# Support OpenAI-compatible providers such as Groq
API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
MODEL = os.getenv("OPENAI_MODEL", "openai/gpt-oss-20b").strip()

BASE_URL = os.getenv(
    "OPENAI_BASE_URL",
    "https://api.groq.com/openai/v1"
).strip()

# Make configuration available to OpenAI-compatible clients
os.environ["OPENAI_API_KEY"] = API_KEY
os.environ["OPENAI_MODEL"] = MODEL
os.environ["OPENAI_BASE_URL"] = BASE_URL
os.environ["OPENAI_API_BASE"] = BASE_URL

# --------------------------------------------------
# Import local core modules
# --------------------------------------------------

from core.simulation import DroneSimulator
from core.agent import agent_executor, indexer
from core.analysis import evaluate_rules

# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("drone-security-analyst")

# --------------------------------------------------
# FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="Drone Security Analyst API",
    description="Backend for real-time drone telemetry and security analysis."
)

# CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# Drone simulator
# --------------------------------------------------

sim = DroneSimulator()

# --------------------------------------------------
# Startup verification
# --------------------------------------------------

@app.on_event("startup")
async def verify_configs():
    if API_KEY:
        logger.info("AI API key detected.")
        logger.info("Configured model: %s", MODEL)
        logger.info("Configured API endpoint: %s", BASE_URL)
    else:
        logger.warning(
            "No AI API key configured. "
            "Rule-based analysis may still work."
        )

    logger.info("Drone Security Analyst backend started.")


# --------------------------------------------------
# API Endpoints
# --------------------------------------------------

@app.get("/")
def health_check():
    return {
        "status": "online",
        "message": "Drone Security Agent is active."
    }


@app.get("/status")
def get_drone_status():
    """Returns simulated drone telemetry."""
    return sim.generate_telemetry()


@app.get("/stream")
def get_video_stream():
    """Returns the latest simulated frame description."""
    return sim.generate_frame_description()


@app.post("/process-tick")
async def process_drone_tick():
    """
    Executes one cycle of the agent workflow:
    1. Generates simulated drone telemetry.
    2. Generates a simulated frame description.
    3. Runs the LangGraph agent.
    4. Indexes the frame in ChromaDB.
    """

    telemetry = sim.generate_telemetry()
    frame = sim.generate_frame_description()

    inputs = {
        "telemetry": telemetry,
        "frame": frame,
        "logs": []
    }

    try:
        result = await agent_executor.ainvoke(inputs)

        return {
            "status": "success",
            "analysis": result.get("analysis"),
            "is_alert": result.get("is_alert"),
            "alerts": result.get("alerts", []),
            "severity": result.get("severity", "low"),
            "telemetry": telemetry,
            "frame": frame
        }

    except Exception as e:
        logger.exception("Drone processing failed.")

        raise HTTPException(
            status_code=500,
            detail=f"Drone processing failed: {str(e)}"
        )


@app.get("/search")
def search_history(
    query: str = Query(
        ...,
        description="Search query, for example: blue truck"
    )
):
    """Search indexed drone frames."""

    try:
        results = indexer.search_frames(query)

        return {
            "query": query,
            "results": results
        }

    except Exception:
        logger.exception("Frame search failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to search frame history."
        )


@app.get("/summary")
def summarize_history(
    limit: int = Query(100, ge=1, le=500)
):
    """Create a summary from indexed drone events."""

    rows = indexer.get_recent_frames(limit=limit)

    if not rows:
        return {
            "summary": "No indexed frames yet. Run /process-tick first.",
            "frames": 0,
            "alerts": 0
        }

    alert_rows = [
        row for row in rows
        if str(
            row["metadata"].get("is_alert", "false")
        ).lower() == "true"
    ]

    descriptions = list(
        dict.fromkeys(row["description"] for row in rows)
    )

    summary = (
        f"Indexed {len(rows)} frame(s). "
        f"{len(alert_rows)} frame(s) contain alert flags. "
        "Observed events: "
        + "; ".join(descriptions[:8])
    )

    return {
        "summary": summary,
        "frames": len(rows),
        "alerts": len(alert_rows),
        "events": descriptions
    }


@app.get("/ask")
def ask_history(
    question: str = Query(
        ...,
        min_length=3,
        max_length=500
    )
):
    """Answer using retrieved drone frame history."""

    results = indexer.search_frames(
        question,
        n_results=5
    )

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]

    if not docs:
        return {
            "question": question,
            "answer": (
                "No matching indexed frames were found. "
                "Run /process-tick to add simulated observations."
            )
        }

    evidence = [
        f"Frame: {doc}; metadata: {meta}"
        for doc, meta in zip(docs, metas)
    ]

    answer = (
        "Based on the closest indexed frames:\n"
        + "\n".join(evidence)
    )

    return {
        "question": question,
        "answer": answer,
        "evidence_count": len(docs)
    }
