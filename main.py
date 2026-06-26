import argparse
import csv
import json
from pathlib import Path
from typing import Any

from src.config_loader import get_enabled_searches
from src.job_store import (
    get_duplicate_key,
    get_job_url,
    initialize_database,
    mark_applied,
    remove_applied_jobs,
    upsert_jobs,
)
from src.linkedin_scraper import run
from src.settings import OUTPUT_FILE


CSV_FILE = Path(OUTPUT_FILE).with_suffix(".csv")

CSV_COLUMNS = [
    "Job Title",
    "Company",
    "Location",
    "Job URL",
    "Posted",
    "Search Role",
    "Search City",
]


def remove_duplicates(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique_jobs = []
    seen_keys = set()

    for job in jobs:
        duplicate_key = get_duplicate_key(job)

        if not duplicate_key:
            unique_jobs.append(job)
            continue

        if duplicate_key in seen_keys:
            continue

        seen_keys.add(duplicate_key)
        unique_jobs.append(job)

    return unique_jobs


def save_json(jobs: list[dict[str, Any]]) -> None:
    output_path = Path(OUTPUT_FILE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(jobs, file, indent=4, ensure_ascii=False)


def save_csv(jobs: list[dict[str, Any]]) -> None:
    CSV_FILE.parent.mkdir(parents=True, exist_ok=True)

    with CSV_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        for job in jobs:
            writer.writerow(
                {
                    "Job Title": job.get("title", ""),
                    "Company": job.get("companyName", ""),
                    "Location": job.get("location", ""),
                    "Job URL": get_job_url(job),
                    "Posted": job.get("postedAt", ""),
                    "Search Role": job.get("searchRole", ""),
                    "Search City": job.get("searchCity", ""),
                }
            )


def print_header() -> None:
    print("=" * 37)
    print("Job Hunter")
    print("=" * 37)
    print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect LinkedIn jobs.")
    parser.add_argument(
        "--mark-applied",
        help="Mark a LinkedIn job URL as already applied.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    initialize_database()

    if args.mark_applied:
        mark_applied(args.mark_applied)
        print("Marked job as applied.")
        return

    searches = get_enabled_searches()
    all_jobs = []

    print_header()

    if not searches:
        print("No enabled LinkedIn searches found.")
        return

    for search in searches:
        role = search["role"]
        for url_entry in search["urls"]:
            city = url_entry["city"]
            label = f"{role} - {city}" if city else role
            print(f"Running {label}...")

            try:
                jobs = run(url_entry["url"])
            except Exception as error:
                print(f"ERROR: {error}")
                print()
                continue

            for job in jobs:
                job["searchRole"] = role
                job["searchCity"] = city

            all_jobs.extend(jobs)
            print(f"OK {len(jobs)} jobs")
            print()

    unique_jobs = remove_duplicates(all_jobs)
    duplicates_removed = len(all_jobs) - len(unique_jobs)
    saved_to_database = upsert_jobs(unique_jobs)
    final_jobs = remove_applied_jobs(unique_jobs)
    applied_skipped = len(unique_jobs) - len(final_jobs)

    save_json(final_jobs)
    save_csv(final_jobs)

    print("-" * 37)
    print()
    print(f"Collected: {len(all_jobs)}")
    print(f"Duplicates removed: {duplicates_removed}")
    print(f"Already applied skipped: {applied_skipped}")
    print(f"Final jobs: {len(final_jobs)}")
    print()
    print(f"Saved to database: {saved_to_database}")
    print()
    print("Saved:")
    print(OUTPUT_FILE)
    print(str(CSV_FILE).replace("\\", "/"))
    print()
    print("Done.")


if __name__ == "__main__":
    main()
