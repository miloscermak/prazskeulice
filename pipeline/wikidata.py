import time

import requests

ENDPOINT = "https://query.wikidata.org/sparql"
HEADERS = {
    "User-Agent": "PrazskeUliceStats/1.0 (osobni datovy projekt)",
    "Accept": "application/sparql-results+json",
}

def sparql(query: str, retries: int = 3) -> dict:
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(
                ENDPOINT, params={"query": query}, headers=HEADERS, timeout=120
            )
            response.raise_for_status()
            return response.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as error:
            if isinstance(error, requests.HTTPError):
                status = error.response.status_code
                if status != 429 and status < 500:
                    raise
            if attempt == retries:
                raise
            wait = 10 * attempt
            print(f"  Wikidata neodpověděla úspěšně. Další pokus za {wait} s…")
            time.sleep(wait)


def val(binding: dict, key: str) -> str | None:
    return binding.get(key, {}).get("value")


def qid(uri: str | None) -> str | None:
    return uri.rsplit("/", 1)[-1] if uri else None
