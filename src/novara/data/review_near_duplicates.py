# src/novara/data/review_near_duplicates.py

"""Apply explicit, hash-pinned human adjudications to prepared JSONL data."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path


def apply_review(input_path: str | Path, decisions_path: str | Path, output_path: str | Path) -> dict:
    decisions = json.loads(Path(decisions_path).read_text(encoding='utf-8'))
    rows = decisions.get('decisions')
    if not isinstance(rows, list) or not rows:
        raise ValueError('No explicit review decisions found')
    drop = {}
    for item in rows:
        digest, reason = item.get('drop_sha256'), item.get('reason')
        if not isinstance(digest, str) or len(digest) != 64 or not reason:
            raise ValueError('Each decision requires a SHA-256 and reason')
        if digest in drop:
            raise ValueError(f'Duplicate decision for {digest}')
        drop[digest] = reason
    seen, removed = set(), []
    source, output = Path(input_path), Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with source.open(encoding='utf-8') as inp, output.open('w', encoding='utf-8', newline='\n') as out:
        for line_no, line in enumerate(inp, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            text = row.get('text')
            if not isinstance(text, str):
                raise ValueError(f'Invalid text at line {line_no}')
            digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
            if digest in drop:
                removed.append({'line': line_no, 'sha256': digest, 'reason': drop[digest]})
                seen.add(digest)
                continue
            out.write(json.dumps(row, ensure_ascii=False) + '\n')
    missing = sorted(set(drop) - seen)
    if missing:
        output.unlink(missing_ok=True)
        raise ValueError(f'Review target hash not found: {missing}')
    return {'input': str(source), 'output': str(output), 'removed_count': len(removed), 'removed': removed}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True)
    parser.add_argument('--decisions', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    print(json.dumps(apply_review(args.input, args.decisions, args.output), ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()