import json
import tempfile
from pathlib import Path

MODEL = "anthropic/claude-haiku-4.5"
API_URL = "https://openrouter.ai/api/v1/chat/completions"
DATA_DIR = Path(__file__).parent / "data"


def street_value(values, street, default=None):
    # Starší odpovědi jsou podle názvu. Ruční revize může rozlišit stejnojmenné ulice.
    if street["qid"] in values:
        return values[street["qid"]]
    return values.get(street["nazev"], default)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_text(path, content):
    # Přerušení zápisu nesmí zničit poslední uloženou dávku.
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as temporary:
        temporary_path = Path(temporary.name)
        try:
            temporary.write(content)
            temporary.close()
            if path.exists():
                temporary_path.chmod(path.stat().st_mode & 0o777)
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)


def write_json(path, data):
    write_text(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def llm_answers(prompt, api_key, batch_size):
    import requests

    response = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        },
        timeout=180,
    )
    response.raise_for_status()
    try:
        content = response.json()["choices"][0]["message"]["content"]
        content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        answers = json.loads(content)
    except (KeyError, IndexError, AttributeError, TypeError, ValueError) as error:
        raise ValueError("OpenRouter vrátil nečitelnou odpověď.") from error
    if not isinstance(answers, list):
        raise ValueError("Odpověď modelu musí být pole.")

    by_id = {}
    duplicates = set()
    for answer in answers:
        item_id = answer.get("id") if isinstance(answer, dict) else None
        if type(item_id) is not int or not 1 <= item_id <= batch_size:
            continue
        if item_id in by_id:
            duplicates.add(item_id)
        by_id[item_id] = answer
    return {item_id: answer for item_id, answer in by_id.items() if item_id not in duplicates}
