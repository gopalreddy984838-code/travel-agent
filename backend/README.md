# Travel Planning AI — Backend

This folder contains the complete backend found in the uploaded project archive:
FastAPI routes, LangGraph agents/workflow, state, MCP client and all three MCP
server scripts, observability setup, tests, and the retained legacy Streamlit
reference.

> The uploaded ZIP did not contain a React/Vite `frontend/` directory. The
> frontend is therefore not fabricated or included in this backend package.

## Backend layout

```text
backend/
├── api/
│   ├── __init__.py
│   ├── main.py
│   └── schemas.py
├── observability/
│   ├── __init__.py
│   └── setup.py
├── mcp_servers/
│   ├── aviation_mcp_server.py
│   ├── tavily_mcp_server.py
│   └── weather_mcp_server.py
├── tests/
│   └── test_api_schemas.py
├── legacy/
│   ├── frontend_streamlit.py
│   └── aviation_weather_tavily_server.py
├── agents.py
├── graph.py
├── state.py
├── config.py
├── mcp_client.py
├── check.py
├── .env.example
├── .gitignore
├── .python-version
├── pyproject.toml
└── requirements.txt
```

## 1. Setup (Windows PowerShell)

Run commands from this `backend` directory:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and enter your own AI Credits, Tavily, AviationStack and
OpenWeatherMap credentials. Keep `.env` private and never commit it.

Python version: the archive's `.python-version` is retained. The dependency
manifest supports Python 3.11 or newer; use the Python version compatible with
your installed package wheels.

## 2. PostgreSQL

The graph uses `AsyncPostgresSaver` when `DATABASE_URL` is configured. Create
the database first and set a valid connection string in `.env`, for example:

```env
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/travel_planning
```

If `DATABASE_URL` is blank, the graph runs without persistent checkpointing.
The database server and credentials must be valid before starting the API when
PostgreSQL checkpointing is enabled.

## 3. Start the FastAPI backend

From the `backend` directory, with `.venv` activated and `.env` configured:

```powershell
uvicorn api.main:api --reload --host 0.0.0.0 --port 8000
```

Health endpoint:

```text
http://localhost:8000/health
```

API documentation:

```text
http://localhost:8000/docs
```

## 4. MCP server arrangement

`mcp_client.py` launches these three scripts as separate stdio subprocesses
using the active Python interpreter:

- `mcp_servers/aviation_mcp_server.py`
- `mcp_servers/weather_mcp_server.py`
- `mcp_servers/tavily_mcp_server.py`

The server scripts load environment values from the backend `.env` file.
No user-specific absolute Windows executable paths are required.

Expected tools:
- AviationStack: `search_flights`, `list_airports`, `list_airlines`
- Weather: `get_current_weather`, `get_weather_forecast`
- Tavily: `tavily_search`

## 5. Run tests

Syntax check all Python files:

```powershell
python -m compileall -q .
```

Run the included tests:

```powershell
python -m pytest -q
```

The included test suite currently contains API schema tests. These do not
verify live LLM, MCP provider, PostgreSQL or complete travel workflow access.
The `check.py` script performs live MCP calls and requires valid provider keys
and network access:

```powershell
python check.py
```

## 6. Run with React frontend

The uploaded ZIP contains no React/Vite frontend files. If you have a separate
frontend project, keep it beside this folder:

```text
project-root/
├── backend/
└── frontend/
```

Run the frontend in its own terminal from `frontend/` after installing its
Node dependencies. Configure its API base URL to `http://localhost:8000`.

## Runtime caveats identified from the supplied source

- `agents.py` constructs the LLM at import time. `AI_CREDITS_API_KEY` must be
  present in `.env` before importing or starting the API.
- The synchronous agent functions call MCP wrappers through `asyncio.run()`.
  The complete FastAPI/LangGraph execution should be tested in the actual
  environment; a running event loop in the same execution thread can make
  `asyncio.run()` fail.
- The input guardrail is implemented inside `supervisor_agent`; the archive
  does not contain a separate NeMo Guardrails configuration.
- Logfire and Langfuse initialization is optional and depends on valid tokens.
- This reorganization preserves the supplied agent prompts and graph routing;
  it does not claim to repair every runtime or provider-specific issue.

## Security

The original archive included `.env` and a `.git` directory. The real `.env`,
Git internals, bytecode caches and pytest caches are not copied into this
organized archive. Create your own `.env` from `.env.example`. Rotate any
credentials that were exposed in a shared archive.
