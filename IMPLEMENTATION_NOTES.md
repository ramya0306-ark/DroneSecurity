# Implementation notes for the updated prototype

The upstream project was used as a learning/reference codebase. The changes in this version are documented below; review and understand them before using or submitting this work.

## Added / changed
- `backend/core/analysis.py`: deterministic, testable security rules and severity categories.
- `backend/core/agent.py`: rules-first analysis, optional OpenAI explanatory enrichment, optional API-key mode, and indexing of complete metadata.
- `backend/core/indexing.py`: persistent DB path independent of the working directory, normalized metadata, duplicate-safe upsert, empty-index handling, and recent-frame retrieval.
- `backend/core/simulation.py`: sequential unique frame IDs and timezone-aware timestamps.
- `backend/main.py`: structured alert fields plus `/summary` and `/ask` history routes.
- `backend/tests/test_analysis.py`: three unit tests for the key alert cases.
- `.env.example`: safe configuration template; do not commit real API keys.

## Important scope note
The source assignment allows simulated text frame descriptions. This prototype does not ingest actual camera video or perform visual object detection. `/ask` is retrieval-grounded and returns indexed evidence; it is not a persistent multi-turn chat memory. Those are honest limitations to state in the report/demo.
