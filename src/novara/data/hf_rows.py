"""Bounded, revision-pinned Hugging Face dataset viewer intake."""
import argparse, json, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://datasets-server.huggingface.co"
API = "https://huggingface.co/api/datasets/"

def _get_json(url):
    req = Request(url, headers={"User-Agent": "AM-NOVARA-dataset-intake/0.2"})
    with urlopen(req, timeout=45) as response:
        return json.load(response)

def fetch_rows(dataset, config, split, output, limit=1000, page_size=100,
               license_label="UNVERIFIED", source_id="huggingface-dataset"):
    if limit < 1 or page_size < 1 or page_size > 100:
        raise ValueError("limit and page_size must be positive; page_size <= 100")
    metadata = _get_json(API + dataset)
    revision = metadata.get("sha")
    if not revision:
        raise RuntimeError("Could not resolve dataset revision")
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows, offset, mode = [], 0, "rows_api"
    try:
        while len(rows) < limit:
            params = urlencode({"dataset": dataset, "config": config, "split": split,
                                "offset": offset, "length": min(page_size, limit-len(rows))})
            payload = _get_json(BASE + "/rows?" + params)
            page = payload.get("rows", [])
            if not page:
                break
            rows.extend(page)
            offset += len(page)
            if len(page) < min(page_size, limit - len(rows) + len(page)):
                break
            time.sleep(0.1)
    except (HTTPError, URLError, TimeoutError, ValueError):
        if rows:
            mode = "rows_api_partial"
        else:
            mode = "first_rows_preview"
            params = urlencode({"dataset": dataset, "config": config, "split": split})
            payload = _get_json(BASE + "/first-rows?" + params)
            rows = payload.get("rows", [])[:limit]
    # The datasets-server /rows endpoint does not expose a revision selector.
    # Guard against a moving default branch by checking the Hub head again before
    # persisting records. For strict historical reads, use files resolved by SHA.
    final_metadata = _get_json(API + dataset)
    final_revision = final_metadata.get("sha")
    if final_revision != revision:
        raise RuntimeError(
            f"Dataset head changed during intake ({revision} -> {final_revision}); "
            "discard this sample and retry against a stable revision."
        )
    with path.open("w", encoding="utf-8") as out:
        for item in rows:
            out.write(json.dumps({
                "source_id": source_id, "license": license_label,
                "revision": revision, "dataset": dataset, "config": config,
                "split": split, "row": item.get("row", {})
            }, ensure_ascii=False) + "\n")
    return {"dataset": dataset, "revision": revision, "config": config, "split": split,
            "rows_written": len(rows), "requested_limit": limit, "fetch_mode": mode,
            "preview_only": mode == "first_rows_preview", "license_label": license_label,
            "revision_head_stable": True,
            "revision_mode": "datasets-server rows API head-checked; not a historical revision selector",
            "output": str(path)}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", required=True); p.add_argument("--config", default="default")
    p.add_argument("--split", default="train"); p.add_argument("--output", required=True)
    p.add_argument("--limit", type=int, default=1000); p.add_argument("--page-size", type=int, default=100)
    p.add_argument("--source-id", required=True); p.add_argument("--license", dest="license_label", required=True)
    a = p.parse_args()
    print(json.dumps(fetch_rows(a.dataset, a.config, a.split, a.output, a.limit,
                                a.page_size, a.license_label, a.source_id), indent=2))

if __name__ == "__main__":
    main()