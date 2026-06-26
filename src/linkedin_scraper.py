import os
from typing import Any

from apify_client import ApifyClient
from dotenv import load_dotenv

from src.settings import (
    ACTOR_ID,
    MAX_JOBS_PER_SEARCH,
    SCRAPE_COMPANY,
    SPLIT_BY_LOCATION,
)


def run(search_url: str) -> list[dict[str, Any]]:
    load_dotenv()

    api_token = os.getenv("APIFY_API_TOKEN")
    if not api_token:
        raise RuntimeError("APIFY_API_TOKEN is missing")

    client = ApifyClient(api_token)

    actor_input = {
        "count": MAX_JOBS_PER_SEARCH,
        "scrapeCompany": SCRAPE_COMPANY,
        "splitByLocation": SPLIT_BY_LOCATION,
        "urls": [
            search_url,
        ],
    }

    actor_run = client.actor(ACTOR_ID).call(
        run_input=actor_input,
        logger=None,
    )
    dataset = client.dataset(actor_run.default_dataset_id)

    return dataset.list_items().items
