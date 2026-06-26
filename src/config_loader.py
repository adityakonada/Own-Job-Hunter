import json
from typing import Any


CONFIG_FILE = "config/linkedin_searches.json"


def load_searches() -> dict[str, Any]:
    """Load all search configurations."""

    with open(CONFIG_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_url_entry(url_entry: dict[str, Any]) -> dict[str, Any]:
    """Normalize a configured LinkedIn URL entry."""

    return {
        "city": str(url_entry.get("city", "")).strip(),
        "enabled": bool(url_entry.get("enabled", True)),
        "url": str(url_entry.get("url", "")).strip(),
    }


def normalize_url_entries(urls: Any) -> list[dict[str, Any]]:
    """Return enabled URL entries from the supported config shapes."""

    if isinstance(urls, list):
        return [
            normalize_url_entry(url_entry)
            for url_entry in urls
            if isinstance(url_entry, dict)
        ]

    if isinstance(urls, dict):
        daily_url = str(urls.get("daily", "")).strip()
        if not daily_url:
            return []

        return [
            {
                "city": str(urls.get("city", "")).strip(),
                "enabled": True,
                "url": daily_url,
            }
        ]

    return []


def get_enabled_searches() -> list[dict[str, Any]]:
    """Return enabled searches with enabled LinkedIn URL entries."""

    config = load_searches()
    enabled_searches = []

    for search in config["searches"]:
        if not search.get("enabled", False):
            continue

        url_entries = [
            url_entry
            for url_entry in normalize_url_entries(search.get("urls", []))
            if url_entry["enabled"] and url_entry["url"]
        ]

        if not url_entries:
            continue

        enabled_searches.append(
            {
                "role": search["role"],
                "priority": search.get("priority"),
                "urls": url_entries,
            }
        )

    return enabled_searches
