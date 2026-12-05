"""Validate, deduplicate and format instruction data with assistant-only labels."""
import argparse
import hashlib
import json
from pathlib import Path

from ..tokenizer import NovaraTokenizer


def _messages(row):
    raw = row.get("messages")
    if isinstance(raw, list):
        result = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            role, content = item.get("role"), item.get("content", "")
            if role in {"system", "user", "assistant"} and isinstance(content, str) and content.strip():
                result.append((role, content.strip()))
        return result
    prompt = row.get("instruction", row.get("prompt", row.get("question", "")))
    extra = row.get("input", "")
    answer = row.get("output", row.get("response", row.get("answer", "")))
    if not isinstance(prompt, str) or not isinstance(answer, str):
        return []
    prompt = prompt.strip()
    if isinstance(extra, str) and extra.strip():
        prompt += "\n\n" + extra.strip()
    if not prompt or not answer.strip():
        return []
    return [("user", prompt), ("assistant", answer.strip())]


def _canonical(messages):
    return json.dumps(messages, ensure_ascii=False, separators=(",", ":"))


def _format(messages, tok, max_seq_len):
    # Each assistant turn is supervised; system/user content and all role markers are masked.
    sequence, labels = [tok.bos_token_id], [-100]
    for role, content in messages:
        marker = tok.sep_token_id if role == "system" else tok.user_token_id if role == "user" else tok.assistant_token_id
        ids = tok.encode(content)
        if role == "assistant":
            segment = [marker] + ids + [tok.eos_token_id]
            segment_labels = [-100] + ids + [tok.eos_token_id]
        else:
            segment = [marker] + ids
            segment_labels = [-100] * len(segment)
        sequence.extend(segment)
        labels.extend(segment_labels)
    # Do not left-truncate: it could silently remove the user prompt. Oversize examples are skipped.
    if len(sequence) > max_seq_len:
        return None
    if len(sequence) < 2 or len(sequence) != len(labels) or not any(x != -100 for x in labels):
        return None
    return {"input_ids": sequence[:-1], "labels": labels[1:]}


def prepare_sft(input_path, tokenizer_path, output_path, max_seq_len=2048,
                validation_input=None, require_provenance=False):
    if max_seq_len < 8:
        raise ValueError("max_seq_len must be at least 8")
    tok = NovaraTokenizer(tokenizer_path)
    if tok.user_token_id is None or tok.assistant_token_id is None or tok.eos_token_id is None:
        raise ValueError("Tokenizer missing conversation special tokens")
    out = Path(output_path); out.parent.mkdir(parents=True, exist_ok=True)
    seen, train_hashes, validation_hashes = set(), set(), set()
    kept = skipped = duplicates = assistant_tokens = 0
    source_counts = {}
    source_revisions = {}

    def rows(path, destination, split):
        nonlocal kept, skipped, duplicates, assistant_tokens
        with Path(path).open(encoding="utf-8") as src:
            for line_no, line in enumerate(src, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON at {path}:{line_no}") from exc
                if not isinstance(row, dict):
                    skipped += 1; continue
                source = row.get("source", row.get("source_name"))
                source_id = row.get("source_id")
                source_revision = row.get("source_revision", row.get("revision"))
                license_name = row.get("license", row.get("license_id"))
                if require_provenance and not all(isinstance(value, str) and value.strip()
                        for value in (source_id, source_revision, license_name)):
                    raise ValueError(f"Missing source_id/source_revision/license provenance at {path}:{line_no}")
                if source:
                    source_counts[str(source)] = source_counts.get(str(source), 0) + 1
                messages = _messages(row)
                if not messages or not any(role == "user" for role, _ in messages) or not any(role == "assistant" for role, _ in messages):
                    skipped += 1; continue
                # Reject malformed order where an assistant answer precedes any user request.
                first_user = next(i for i, (role, _) in enumerate(messages) if role == "user")
                if any(role == "assistant" for role, _ in messages[:first_user]):
                    skipped += 1; continue
                key = hashlib.sha256(_canonical(messages).encode("utf-8")).hexdigest()
                target_set = train_hashes if split == "train" else validation_hashes
                # Check cross-split contamination before the global duplicate filter.
                # Otherwise a validation copy of a training row is silently skipped
                # and never reaches the leakage gate below.
                if split == "validation" and key in train_hashes:
                    raise ValueError("Train/validation instruction leakage: duplicate example")
                if key in seen:
                    duplicates += 1; continue
                formatted = _format(messages, tok, max_seq_len)
                if formatted is None:
                    skipped += 1; continue
                if source_id and source_revision:
                    formatted["source_id"] = str(source_id)
                    formatted["source_revision"] = str(source_revision)
                    formatted["license"] = str(license_name or "")
                    provenance_key = f"{source_id}@{source_revision}"
                    source_revisions[provenance_key] = source_revisions.get(provenance_key, 0) + 1
                seen.add(key); target_set.add(key)
                assistant_tokens += sum(token != -100 for token in formatted["labels"])
                destination.write(json.dumps(formatted, ensure_ascii=False) + "\n")
                kept += 1

    with out.open("w", encoding="utf-8") as dst:
        rows(input_path, dst, "train")
    validation_count = 0
    validation_out = None
    if validation_input:
        validation_out = out.with_name(out.stem + ".validation" + out.suffix)
        before = kept
        with validation_out.open("w", encoding="utf-8") as dst:
            rows(validation_input, dst, "validation")
        validation_count = kept - before
        overlap = train_hashes.intersection(validation_hashes)
        if overlap:
            raise ValueError(f"Train/validation instruction leakage: {len(overlap)} duplicate examples")
    manifest = {
        "schema_version": 4, "input": str(input_path),
        "input_sha256": hashlib.sha256(Path(input_path).read_bytes()).hexdigest(),
        "validation_input": str(validation_input) if validation_input else None,
        "validation_input_sha256": hashlib.sha256(Path(validation_input).read_bytes()).hexdigest() if validation_input else None,
        "tokenizer_identity": tok.metadata(), "records_kept": len(train_hashes),
        "records_kept_total": kept,
        "train_records": len(train_hashes), "validation_records": validation_count,
        "records_skipped": skipped, "exact_duplicates_removed": duplicates,
        "assistant_supervised_tokens": assistant_tokens, "max_seq_len": max_seq_len,
        "source_record_counts": source_counts,
        "source_revisions": source_revisions,
        "outputs": {"train": {"path": out.name,
                               "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}},
        "loss_mask": "assistant message content and EOS only; system/user markers and content masked",
        "validation_output": str(validation_out) if validation_out else None,
        "provenance_policy": "source_id/source_revision/license required" if require_provenance else "record when supplied; review before training"
    }
    if validation_out:
        manifest["outputs"]["validation"] = {
            "path": validation_out.name,
            "sha256": hashlib.sha256(validation_out.read_bytes()).hexdigest(),
        }
    manifest_path = out.with_suffix(out.suffix + ".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    if not train_hashes:
        raise ValueError("No usable instruction/response records were prepared")
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", required=True); p.add_argument("--tokenizer", required=True)
    p.add_argument("--output", required=True); p.add_argument("--max-seq-len", type=int, default=2048)
    p.add_argument("--validation-input"); p.add_argument("--require-provenance", action="store_true")
    a = p.parse_args()
    print(json.dumps(prepare_sft(a.input, a.tokenizer, a.output, a.max_seq_len,
                                 a.validation_input, a.require_provenance), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()