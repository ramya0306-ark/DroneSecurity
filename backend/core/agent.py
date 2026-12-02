
import json
import os
from typing import TypedDict, List

from dotenv import load_dotenv
from langgraph.graph import StateGraph, END

from core.analysis import evaluate_rules
from core.indexing import FrameIndexer

# Load environment variables before configuring the model
load_dotenv()

indexer = FrameIndexer()


class AgentState(TypedDict, total=False):
    telemetry: dict
    frame: dict
    analysis: str
    is_alert: bool
    alerts: list
    severity: str
    logs: List[str]


# --------------------------------------------------
# AI MODEL CONFIGURATION
# Supports Groq through its OpenAI-compatible API
# --------------------------------------------------

_llm = None

api_key = os.getenv("OPENAI_API_KEY", "").strip()
model_name = os.getenv(
    "OPENAI_MODEL",
    "openai/gpt-oss-20b"
).strip()

base_url = os.getenv(
    "OPENAI_BASE_URL",
    "https://api.groq.com/openai/v1"
).strip()

if api_key:
    try:
        from langchain_openai import ChatOpenAI

        _llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            base_url=base_url,
            temperature=0
        )

        print(f"[+] AI model configured: {model_name}")
        print(f"[+] AI provider endpoint: {base_url}")

    except Exception as exc:
        print(
            f"[-] LLM initialization failed. "
            f"Using rule-based analysis: {exc}"
        )

else:
    print(
        "[-] No AI API key configured. "
        "Using rule-based analysis."
    )


# --------------------------------------------------
# SECURITY ANALYSIS NODE
# --------------------------------------------------

def analyze_security_node(state: AgentState):

    # Always run deterministic security rules first
    rules = evaluate_rules(
        state["telemetry"],
        state["frame"]
    )

    analysis = (
        " ".join(alert["reason"] for alert in rules["alerts"])
        or "No rule-based security or safety alert detected."
    )

    # Use AI only when the API key and model are available
    if _llm:

        prompt = (
            "Analyze this simulated drone event. "
            "Return concise, grounded findings. "
            "Do not invent objects or events. "
            "Explain whether the deterministic alerts are justified.\n\n"
            + json.dumps(
                {
                    "telemetry": state["telemetry"],
                    "frame": state["frame"],
                    "rule_result": rules
                },
                indent=2
            )
        )

        try:
            response = _llm.invoke(prompt)

            ai_analysis = str(response.content).strip()

            if ai_analysis:
                analysis = ai_analysis

        except Exception as exc:
            print(
                f"[-] AI analysis failed: "
                f"{type(exc).__name__}"
            )

            analysis += (
                " (AI enrichment unavailable; "
                "rule-based analysis retained.)"
            )

    return {
        "analysis": analysis,
        "is_alert": rules["is_alert"],
        "alerts": rules["alerts"],
        "severity": rules["severity"]
    }


# --------------------------------------------------
# FRAME INDEXING NODE
# --------------------------------------------------

def index_data_node(state: AgentState):

    indexer.index_frame(
        frame_id=state["frame"]["frame_id"],
        description=state["frame"]["description"],
        metadata={
            "timestamp": state["telemetry"].get(
                "timestamp", ""
            ),
            "altitude": state["telemetry"].get(
                "altitude", 0
            ),
            "is_alert": bool(
                state.get("is_alert", False)
            ),
            "severity": state.get(
                "severity", "low"
            ),
            "analysis": state.get(
                "analysis", ""
            )[:500]
        }
    )

    return {
        "logs": [
            f"Frame {state['frame']['frame_id']} "
            "indexed successfully."
        ]
    }


# --------------------------------------------------
# LANGGRAPH WORKFLOW
# --------------------------------------------------

workflow = StateGraph(AgentState)

workflow.add_node(
    "analyze",
    analyze_security_node
)

workflow.add_node(
    "index",
    index_data_node
)

workflow.set_entry_point("analyze")

workflow.add_edge(
    "analyze",
    "index"
)

workflow.add_edge(
    "index",
    END
)

agent_executor = workflow.compile()
