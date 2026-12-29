

Draft · 29 December 2026

## The plan in brief

Build a FastAPI backend that takes a partly hidden word, asks a local Qwen3 model for candidates, then checks and ranks them in plain Python. It grows in ten evolutions. Each adds one feature, leaves the app runnable and ends at a checkpoint. The core feature works by E4; database, accounts and security follow.

|   |   |   |
|---|---|---|
|Step|Feature added|You can now|
|E1|Running server|Call `GET /health`|
|E2|Pattern validation|Call `POST /complete` with mock words|
|E3|AI candidates|Get words from Qwen3|
|E4|Ranking|Get filtered, scored words|
|E5|Agent|Recover from weak model output|
|E6|Saving history|Store every prediction|
|E7|Reading history|List and open past predictions|
|E8|Accounts|Register, log in, see your profile|
|E9|Private data|See only your own history|
|E10|Release hardening|Connect a frontend and hand over the project|

Testing and documentation happen in every step instead of waiting until the end.

## Rules fixed before coding

- `*` means exactly one letter. Input is letters and `*` only, 2 to 20 characters, with at least one of each.
- Output is uppercase. `APP*E` can only match words starting APP and ending E, so AMPLE is not valid for it. Use `A**LE` to get both APPLE and AMPLE.
- Scores are relative ranks that sum to 100, not probabilities.
- A candidate that fits the pattern may still not be a real word. This version trusts the model on that.

## Directory map

```text
word-completer/
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── api/        routes.py, auth.py, dependencies.py
│   ├── agent/      word_agent.py
│   ├── ai/         llm.py, prompts.py
│   ├── services/   validation.py, ranking.py, history.py, authentication.py
│   ├── schemas/    word.py, user.py, token.py
│   ├── models/     user.py, prediction.py
│   └── db/         base.py, database.py
├── alembic/
├── tests/
├── .env  .env.example  .gitignore
├── alembic.ini
├── pyproject.toml
└── README.md
```

Every folder under `src/` also gets an empty `__init__.py`. Two files are new compared with your draft: `config.py` (one place for settings) and `services/history.py` (keeps database queries out of routes). Create each file only in the step that needs it.

**Import direction:** `api → agent → ai and services`, and `services → models → db`. Lower layers never import from `api`.

## What goes where

|   |   |   |   |
|---|---|---|---|
|File|What goes in|Keep out|Step|
|`main.py`|Create app, include routers, add CORS, exception handlers|Business logic|E1|
|`config.py`|`Settings` class reading `.env`|Hard-coded secrets|E1|
|`api/routes.py`|`/health`, `/complete`, `/history` handlers|SQL, prompts, ranking|E1|
|`api/dependencies.py`|`get_agent`, `get_db`, `get_current_user`|Route handlers|E2|
|`api/auth.py`|`/auth/register`, `/auth/login`, `/auth/me`|Hashing and token code|E8|
|`agent/word_agent.py`|`complete(pattern)`, tool definition, retry loop|HTTP and database code|E3|
|`ai/llm.py`|`get_llm()` returning `ChatOllama`|Prompt text|E3|
|`ai/prompts.py`|Prompt templates, `Candidates` output model|Model connection|E3|
|`services/validation.py`|`normalize_pattern`, `matches`|LLM calls|E2|
|`services/ranking.py`|`dedupe`, `score`, `normalize_to_100`|LLM calls|E4|
|`services/history.py`|`save`, `list_for`, `get_one`|HTTP errors|E6|
|`services/authentication.py`|Hash, verify, create user, create and decode token|Route handlers|E8|
|`schemas/word.py`|`CompleteRequest`, `Prediction`, `CompleteResponse`, `HistoryItem`|Database models|E2|
|`schemas/user.py`|`UserCreate`, `UserOut`|Password hash in `UserOut`|E8|
|`schemas/token.py`|`Token`|User fields|E8|
|`db/base.py`|SQLAlchemy `Base`|Engine, models|E6|
|`db/database.py`|Engine and session factory|Queries|E6|
|`models/prediction.py`|`id`, `pattern`, `results` (JSON), `created_at`, later `user_id`|Pydantic schemas|E6|
|`models/user.py`|`id`, `username` (unique), `password_hash`, `created_at`|Plain passwords|E8|

## The ten evolutions

Run the app with `uv run uvicorn src.main:app --reload`. Each step is done only when `uv run pytest` and `uv run ruff check .` also pass.

### E1: Running server

- **Add:** `uv init`; `uv add fastapi "uvicorn[standard]" pydantic-settings python-dotenv`; `uv add --dev pytest httpx ruff`.
- **Build:** `main.py`, `config.py`, `GET /health`, `.gitignore` (including `.env`), `.env.example`. In `pyproject.toml`, set pytest `pythonpath = ["."]`.
- **Test:** `tests/test_api.py` checks health.
- **Checkpoint:** `/health` returns `{"status": "ok"}`. Tag `v0.1`.

### E2: Pattern validation

- **Add:** `POST /complete` returning a fixed mock list.
- **Build:** `schemas/word.py`, `services/validation.py`, `api/dependencies.py`.
- **Test:** valid, lowercase, digit, space and too-long patterns in `test_api.py` and `test_ranking.py`.
- **Checkpoint:** `A**LE` returns 200; `A1*` returns 422. Tag `v0.2`.

### E3: AI candidates

- **Add:** `uv add langchain langchain-ollama`; `ollama pull qwen3:4b`.
- **Build:** `ai/llm.py`, `ai/prompts.py`, a simple `word_agent.py`. Use structured output, turn thinking off (`reasoning=False`) and set a timeout. Put model name and URL in settings.
- **Errors:** Ollama unreachable or timed out returns 503; unreadable output returns 502.
- **Test:** `test_agent.py` with a fake model, so tests run without Ollama.
- **Checkpoint:** a real request returns model words, and stopping Ollama gives 503. Tag `v0.3`.

### E4: Ranking

- **Add:** filtering and scoring.
- **Build:** `services/ranking.py`. Ask the model 3 times; drop words failing `matches`; remove duplicates within each run; give each word `1 / position` points per run; sum; scale to integers totalling 100 by largest remainder; sort by score, then alphabetically.
- **Test:** duplicates, non-matches, empty list, ties, total of 100.
- **Checkpoint:** every returned word fits the pattern and scores total 100, or the list is empty. Tag `v0.4`.

### E5: Agent

- **Add:** tool calling and retry.
- **Build:** in `word_agent.py`, expose `matches` as a `check_pattern` tool. If fewer than 2 valid words remain, retry with the rejected words listed. Cap at 2 retries. Python still validates the final list.
- **Test:** fake model returns bad output first and good output second; another always fails.
- **Checkpoint:** logs show a tool call and the loop always stops. Tag `v0.5`.

### E6: Saving history

- **Add:** `uv add sqlalchemy alembic "psycopg[binary]"`; create a PostgreSQL database; `alembic init alembic`.
- **Build:** `db/`, `models/prediction.py`, `services/history.py` (`save`), `get_db`. Point `alembic/env.py` at `Base.metadata` and the settings URL, and import the models there.
- **Errors:** database unreachable returns 503.
- **Test:** `test_database.py` against a separate test database; put fixtures in `tests/conftest.py`.
- **Checkpoint:** `alembic upgrade head` works on an empty database and each request adds one row. Tag `v0.6`.

### E7: Reading history

- **Add:** `GET /history` (newest first, with `limit` and `offset`) and `GET /history/{prediction_id}`.
- **Build:** `list_for`, `get_one`, `HistoryItem`.
- **Test:** empty list, ordering, unknown ID gives 404.
- **Checkpoint:** saved predictions are still there after a restart. Tag `v0.7`.

### E8: Accounts

- **Add:** `uv add pyjwt "pwdlib[argon2]" python-multipart`.
- **Build:** `models/user.py`, a migration, `schemas/user.py`, `schemas/token.py`, `services/authentication.py`, `api/auth.py`, `get_current_user`. Login takes OAuth2 form data. Tokens carry the user ID and an expiry.
- **Test:** `test_auth.py`: duplicate username, wrong password, expired or altered token.
- **Checkpoint:** register, log in and call `/auth/me`; the database holds only an Argon2 hash. Tag `v0.8`.

### E9: Private data

- **Add:** login required on `/complete` and both history routes.
- **Build:** a migration adding `user_id`. It deletes the ownerless test rows, then makes the column required. Every history query filters by user.
- **Test:** user B asking for user A’s prediction gets 404; no token gets 401.
- **Checkpoint:** two users never see each other’s data. Tag `v0.9`.

### E10: Release hardening

- **Add:** CORS with an explicit origin list from settings, and allowed methods and headers limited to what you use.
- **Build:** finish `README.md` (setup, `.env`, migrations, login flow, examples, architecture).
- **Test:** allowed and disallowed origins; full run of the suite.
- **Checkpoint:** someone can set up from a fresh clone using only the README. Tag `v1.0`.

## Checkpoint routine

Before starting the next step:

1. Explain the new module in your own words.
2. Run tests and Ruff.
3. Try the new feature by hand at `/docs`.
4. Add a few README lines.
5. Commit and tag.

If any of these fails, stay on the current step.