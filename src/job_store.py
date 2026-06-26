import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from src.settings import DATABASE_FILE


def now_utc() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def get_job_url(job: dict[str, Any]) -> str:
    return str(
        job.get("link")
        or job.get("jobUrl")
        or job.get("job_url")
        or job.get("url")
        or ""
    ).strip()


def normalize_job_url(job_url: str) -> str:
    if not job_url:
        return ""

    parts = urlsplit(job_url)
    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            "",
            "",
        )
    )


def get_duplicate_key(job: dict[str, Any]) -> str:
    return normalize_job_url(get_job_url(job))


def connect() -> sqlite3.Connection:
    database_path = Path(DATABASE_FILE)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_key TEXT PRIMARY KEY,
                job_url TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                company TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                posted TEXT NOT NULL DEFAULT '',
                search_role TEXT NOT NULL DEFAULT '',
                search_city TEXT NOT NULL DEFAULT '',
                raw_json TEXT NOT NULL DEFAULT '{}',
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                applied INTEGER NOT NULL DEFAULT 0,
                applied_at TEXT
            )
            """
        )


def upsert_jobs(jobs: list[dict[str, Any]]) -> int:
    saved_count = 0
    timestamp = now_utc()

    with connect() as connection:
        for job in jobs:
            job_key = get_duplicate_key(job)
            job_url = get_job_url(job)

            if not job_key or not job_url:
                continue

            existing = connection.execute(
                "SELECT job_key FROM jobs WHERE job_key = ?",
                (job_key,),
            ).fetchone()

            if existing:
                connection.execute(
                    """
                    UPDATE jobs
                    SET
                        job_url = ?,
                        title = ?,
                        company = ?,
                        location = ?,
                        posted = ?,
                        search_role = ?,
                        search_city = ?,
                        raw_json = ?,
                        last_seen_at = ?
                    WHERE job_key = ?
                    """,
                    (
                        job_url,
                        str(job.get("title", "") or ""),
                        str(job.get("companyName", "") or ""),
                        str(job.get("location", "") or ""),
                        str(job.get("postedAt", "") or ""),
                        str(job.get("searchRole", "") or ""),
                        str(job.get("searchCity", "") or ""),
                        json.dumps(job, ensure_ascii=False),
                        timestamp,
                        job_key,
                    ),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO jobs (
                        job_key,
                        job_url,
                        title,
                        company,
                        location,
                        posted,
                        search_role,
                        search_city,
                        raw_json,
                        first_seen_at,
                        last_seen_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job_key,
                        job_url,
                        str(job.get("title", "") or ""),
                        str(job.get("companyName", "") or ""),
                        str(job.get("location", "") or ""),
                        str(job.get("postedAt", "") or ""),
                        str(job.get("searchRole", "") or ""),
                        str(job.get("searchCity", "") or ""),
                        json.dumps(job, ensure_ascii=False),
                        timestamp,
                        timestamp,
                    ),
                )

            saved_count += 1

    return saved_count


def get_applied_job_keys() -> set[str]:
    with connect() as connection:
        rows = connection.execute(
            "SELECT job_key FROM jobs WHERE applied = 1"
        ).fetchall()

    return {str(row["job_key"]) for row in rows}


def remove_applied_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    applied_job_keys = get_applied_job_keys()

    return [
        job
        for job in jobs
        if get_duplicate_key(job) not in applied_job_keys
    ]


def mark_applied(job_url: str) -> None:
    normalized_url = normalize_job_url(job_url.strip())
    if not normalized_url:
        raise ValueError("Job URL is required")

    timestamp = now_utc()

    with connect() as connection:
        existing = connection.execute(
            "SELECT job_key FROM jobs WHERE job_key = ?",
            (normalized_url,),
        ).fetchone()

        if existing:
            connection.execute(
                """
                UPDATE jobs
                SET applied = 1, applied_at = ?
                WHERE job_key = ?
                """,
                (timestamp, normalized_url),
            )
        else:
            connection.execute(
                """
                INSERT INTO jobs (
                    job_key,
                    job_url,
                    first_seen_at,
                    last_seen_at,
                    applied,
                    applied_at
                )
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                (
                    normalized_url,
                    job_url.strip(),
                    timestamp,
                    timestamp,
                    timestamp,
                ),
            )
