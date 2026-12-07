# Database & Testing Bug Report

## Summary

- **Test Execution Result:** `47 passed, 0 failed, 1 deprecation warning` (`.\venv\Scripts\python.exe -m pytest tests/ -v`)
- **Critical / Blocking Database Bugs Found:** None (`0`)
- **Observations / Non-Blocking Issues Found:** 4 minor items documented below based directly on code inspection and test output.

---

## Observations & Minor Issues

### 1. Third-Party `DeprecationWarning` in `starlette.testclient`
- **Severity:** Info (Warning)
- **Location:** `backend/venv/Lib/site-packages/starlette/testclient.py:36` (observed during `pytest` run)
- **Details:**
  ```text
  DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
  ```
- **Impact:** Does not cause test failures or runtime errors; originates in `starlette` (installed with `fastapi==0.115.9`) when used with `anyio 4.16.0`.

### 2. Test Dependencies (`pytest`, `httpx`) Not Listed in `backend/requirements.txt`
- **Severity:** Low (Tooling / Setup)
- **Location:** `ai-ml-learning-platform/backend/requirements.txt`
- **Details:** `requirements.txt` includes runtime dependencies (`fastapi`, `sqlalchemy`, `pydantic`, etc.) but omits `pytest` and `httpx` (required by `fastapi.testclient.TestClient`).
- **Impact:** In a fresh virtual environment created only from `requirements.txt`, running `pytest` requires installing `pytest` and `httpx` separately (e.g., `pip install pytest httpx` or adding a separate `requirements-dev.txt`).
- **Status:** Open (not modified to avoid altering shared dependency files outside database-testing scope).

### 3. Missing `min_length` / `max_length` Constraints on `topic` and `preference` in `ProgressRequest` & `FeedbackRequest`
- **Severity:** Low (Input Validation)
- **Location:** `ai-ml-learning-platform/backend/app/schemas.py` (`ProgressRequest`, `FeedbackRequest`)
- **Details:** While `QuizRequest.topic` enforces `Field(min_length=1, max_length=120)`, `ProgressRequest.topic: str`, `FeedbackRequest.topic: str`, and `preference: str = "text"` have no length bounds in Pydantic. An empty string `""` for `topic` is accepted by `POST /api/progress` and `POST /api/feedback` and stored in SQLite, and strings longer than `120` / `30` characters are not rejected by SQLite (because SQLite does not enforce `VARCHAR(N)` length limits).
- **Status:** Open (documented without editing `schemas.py` to avoid modifying shared API contract files without team alignment).

### 4. `GET /api/progress` Aggregates `total_attempts` and `average_score` Over the Latest 100 Rows
- **Severity:** Low (Analytics Edge Case)
- **Location:** `ai-ml-learning-platform/backend/app/main.py` (`get_progress`)
- **Details:** `get_progress` queries `.limit(100).all()` and computes `total_attempts` and `average_score` from that 100-item list (`len(attempts)`), rather than querying aggregate count/average across all rows in `quiz_attempts`.
- **Impact:** No effect when a user has `<= 100` attempts; once attempts exceed 100, `total_attempts` stays capped at `100` and `average_score` reflects only the 100 most recent attempts.
- **Status:** Open (documented as observed behavior).
