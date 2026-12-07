# Database & Schema Test Cases

All test cases are implemented in `ai-ml-learning-platform/backend/tests/test_database_and_schemas.py` using isolated temporary SQLite fixtures defined in `ai-ml-learning-platform/backend/tests/conftest.py`.

**Total test cases:** 47

---

## 1. `TestDatabaseConnectionAndSession` (7 cases)

| # | Test Name | Purpose | Expected Outcome |
| ---: | --- | --- | --- |
| 1 | `test_engine_uses_sqlite_and_executes_query` | Verify SQLite dialect, `SELECT 1` execution, and `PRAGMA foreign_keys` | Dialect is `sqlite`, query returns `1`, `PRAGMA foreign_keys` returns `1` |
| 2 | `test_default_database_path_points_to_backend_dir` | Verify default DB path points to `backend/learning_platform.db` | `DEFAULT_DB_PATH.name == "learning_platform.db"` and parent is `backend` |
| 3 | `test_database_file_created_at_temporary_path` | Verify temporary SQLite file is created on disk | `temp_db_path.exists()` and `is_file()` are `True` |
| 4 | `test_session_local_configuration` | Verify `SessionLocal` transactional flags | `autocommit is False` and `autoflush is False` |
| 5 | `test_get_db_yields_and_closes_session_on_exit` | Verify `get_db()` yields a working session and closes it on normal completion | `SELECT 1` succeeds and `session.close()` is invoked on generator exit |
| 6 | `test_get_db_closes_session_on_exception` | Verify `get_db()` rolls back and closes session when an exception occurs | Exception propagates and `session.close()` is still invoked |
| 7 | `test_uncommitted_changes_rollback_cleanly` | Verify rolled-back changes are not persisted | Subsequent session sees `0` rows in `quiz_attempts` |

---

## 2. `TestTableCreationAndInitialization` (4 cases)

| # | Test Name | Purpose | Expected Outcome |
| ---: | --- | --- | --- |
| 8 | `test_tables_created_on_temporary_sqlite_db` | Verify ORM tables are created | `quiz_attempts` and `feedback` exist in `inspect(db_engine).get_table_names()` |
| 9 | `test_quiz_attempts_schema_columns` | Verify `quiz_attempts` columns, nullability, and primary key | Columns `id`, `topic`, `score`, `total`, `preference`, `created_at`; `topic`/`score`/`total` not null; PK `["id"]` |
| 10 | `test_feedback_schema_columns` | Verify `feedback` columns, nullability, and primary key | Columns `id`, `topic`, `rating`, `preference`, `created_at`; `topic`/`rating` not null; PK `["id"]` |
| 11 | `test_create_all_is_idempotent` | Verify re-running `create_all` / `init_db` preserves existing data | Existing `Decision Trees` row remains intact |

---

## 3. `TestQuizAttemptAndFeedbackModels` (6 cases)

| # | Test Name | Purpose | Expected Outcome |
| ---: | --- | --- | --- |
| 12 | `test_insert_and_retrieve_quiz_attempt` | Verify `QuizAttempt` insert, commit, refresh, and lookup by primary key | Auto-generated `id`, `datetime` `created_at`, matching field values |
| 13 | `test_quiz_attempt_default_preference` | Verify default `preference` on `QuizAttempt` | `preference == "text"` and `created_at` populated |
| 14 | `test_insert_and_retrieve_feedback` | Verify `Feedback` insert, commit, refresh, and lookup by primary key | Auto-generated `id`, `datetime` `created_at`, matching field values |
| 15 | `test_feedback_default_preference` | Verify default `preference` on `Feedback` | `preference == "text"` and `created_at` populated |
| 16 | `test_seed_sample_data_is_idempotent_across_restarts` | Verify `seed_sample_data` inserts sample data once and skips duplicates on re-run | First call adds `(3, 2)`; second call adds `(0, 0)`; fresh engine reads exact counts |
| 17 | `test_records_persist_across_separate_engines` | Verify records remain stored on disk across separate SQLAlchemy engines | Fresh engine reads committed `QuizAttempt` and `Feedback` rows |

---

## 4. `TestEmptyDatabaseScenarios` (3 cases)

| # | Test Name | Purpose | Expected Outcome |
| ---: | --- | --- | --- |
| 18 | `test_empty_tables_return_empty_lists` | Verify ORM queries on empty tables | Both `QuizAttempt` and `Feedback` queries return `[]` |
| 19 | `test_get_progress_when_database_is_empty` | Verify `GET /api/progress` on empty DB | HTTP `200` with `{"attempts": [], "total_attempts": 0, "average_score": 0}` |
| 20 | `test_get_recommendations_when_database_is_empty` | Verify `GET /api/recommendations` on empty DB | HTTP `200` with default 3 topic recommendations |

---

## 5. `TestDatabaseConstraintsAndInvalidInputs` (24 cases)

| # | Test Name | Parameters / Scenarios | Expected Outcome |
| ---: | --- | --- | --- |
| 21–23 | `test_quiz_attempt_not_null_constraints` | `missing_field` in `["topic", "score", "total"]` (3 cases) | Raises `sqlalchemy.exc.IntegrityError` |
| 24–25 | `test_feedback_not_null_constraints` | `missing_field` in `["topic", "rating"]` (2 cases) | Raises `sqlalchemy.exc.IntegrityError` |
| 26–29 | `test_quiz_attempt_check_constraints` | `(score, total)` in `[(-1, 5), (0, 0), (1, -5), (6, 5)]` (4 cases) | Raises `sqlalchemy.exc.IntegrityError` |
| 30–32 | `test_feedback_check_constraints` | `invalid_rating` in `[0, 6, -1]` (3 cases) | Raises `sqlalchemy.exc.IntegrityError` |
| 33 | `test_progress_request_schema_constraints` | Missing `topic`, negative `score`, `total <= 0` | Raises `pydantic.ValidationError` |
| 34 | `test_feedback_request_schema_constraints` | Missing `topic`, `rating` in `(0, 6, -1)` | Raises `pydantic.ValidationError` |
| 35 | `test_chat_and_quiz_request_schema_constraints` | Empty/overlong `ChatRequest.message`; empty/overlong `QuizRequest.topic`; `count` outside `3..10` | Raises `pydantic.ValidationError` |
| 36 | `test_post_progress_rejects_score_exceeding_total` | `POST /api/progress` with `score=6, total=5` | HTTP `400` (`"Score cannot exceed total"`), `0` rows saved |
| 37–41 | `test_post_progress_rejects_invalid_payloads_with_422` | Missing `topic`, negative `score`, `total=0`, negative `total`, non-int `score` (5 cases) | HTTP `422`, `0` rows saved |
| 42–44 | `test_post_feedback_rejects_invalid_ratings_with_422` | `rating` in `[0, 6, -1]` (3 cases) | HTTP `422`, `0` rows saved |

---

## 6. `TestProgressAndFeedbackStorageEndpoints` (3 cases)

| # | Test Name | Purpose | Expected Outcome |
| ---: | --- | --- | --- |
| 45 | `test_save_and_retrieve_progress_records` | Verify `POST /api/progress` persistence and `GET /api/progress` aggregation | HTTP `200` `{"saved": True}`, 2 DB rows, `total_attempts=2`, `average_score=70`, percentages `80` and `60` |
| 46 | `test_save_feedback_persists_record` | Verify `POST /api/feedback` persistence in `feedback` table | HTTP `200` `{"saved": True}`, 1 DB row with matching fields and `created_at` |
| 47 | `test_recommendations_prioritize_lowest_average_topics` | Verify `GET /api/recommendations` sorts by lowest average score (max 3) | Returns `"Revise Neural Networks — average 30%"`, `"Revise Decision Trees — average 40%"`, `"Revise Linear Regression — average 60%"` |
