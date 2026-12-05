"""Native, dependency-free byte-level BPE trainer and codec for AM NOVARA."""
import csv
import hashlib
import heapq
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Iterator

SPECIAL_TOKENS = ["[PAD]", "[UNK]", "[BOS]", "[EOS]", "[SEP]", "[USER]", "[ASSISTANT]"]
DEFAULT_FIELDS = (
    "text", "english", "hindi", "marathi", "roman_hinglish", "hinglish",
    "gujarati", "bengali", "tamil", "telugu", "kannada", "malayalam",
    "punjabi", "urdu", "assamese", "odia", "sanskrit", "code", "content",
    "prompt", "completion", "response", "instruction", "output",
)
# Preserve whitespace, split words and punctuation into learnable pieces.
_PRETOKEN_RE = re.compile(r"\s+|[\w]+|[^\w\s]+", re.UNICODE)
_CODE_SUFFIXES = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".kt", ".kts", ".c",
    ".h", ".cpp", ".hpp", ".rs", ".go", ".rb", ".php", ".swift", ".cs",
    ".sql", ".sh", ".bash", ".html", ".css", ".xml", ".yaml", ".yml",
    ".toml", ".json", ".md", ".txt", ".text",
}


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    return "".join(ch for ch in text if ch in "\n\r\t" or (unicodedata.category(ch) != "Cc" and (unicodedata.category(ch) != "Cf" or ch in "\u200c\u200d")))


def _iter_text(paths: Iterable[str | Path], field_keys: Iterable[str] = DEFAULT_FIELDS) -> Iterator[tuple[str, str]]:
    keys = tuple(field_keys)
    for raw_path in paths:
        path = Path(raw_path)
        candidates = sorted(path.rglob("*")) if path.is_dir() else [path]
        for candidate in candidates:
            if not candidate.is_file():
                continue
            suffix = candidate.suffix.lower()
            if suffix in _CODE_SUFFIXES:
                with candidate.open("r", encoding="utf-8", errors="replace") as handle:
                    for line in handle:
                        value = normalize_text(line.rstrip("\r\n"))
                        if value.strip():
                            yield suffix.lstrip("."), value
            elif suffix in {".jsonl", ".ndjson"}:
                with candidate.open("r", encoding="utf-8", errors="replace") as handle:
                    for line in handle:
                        if not line.strip():
                            continue
                        item = json.loads(line)
                        row = item.get("row") if isinstance(item, dict) and isinstance(item.get("row"), dict) else item
                        if isinstance(row, dict):
                            for key in keys:
                                value = row.get(key)
                                if isinstance(value, str) and value.strip():
                                    yield key, normalize_text(value.strip())
            elif suffix in {".csv", ".tsv"}:
                with candidate.open("r", encoding="utf-8", errors="replace", newline="") as handle:
                    reader = csv.DictReader(handle, delimiter="\t" if suffix == ".tsv" else ",")
                    for row in reader:
                        for key in keys:
                            value = row.get(key)
                            if isinstance(value, str) and value.strip():
                                yield key, normalize_text(value.strip())


def _split_bytes(text: str) -> list[tuple[int, ...]]:
    pieces = []
    for match in _PRETOKEN_RE.finditer(text):
        raw = match.group(0).encode("utf-8")
        if raw:
            pieces.append(tuple(byte + 7 for byte in raw))
    return pieces


def _adjacent_counts(sequence: list[int]) -> Counter[tuple[int, int]]:
    return Counter(zip(sequence, sequence[1:]))


def _merge_sequence(sequence: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
    result = []
    i = 0
    while i < len(sequence):
        if i + 1 < len(sequence) and (sequence[i], sequence[i + 1]) == pair:
            result.append(new_id)
            i += 2
        else:
            result.append(sequence[i])
            i += 1
    return result


def _sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
    for item in files:
        with item.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def train_bpe(corpus_paths: Iterable[str | Path], output_path: str | Path,
              vocab_size: int = 32000, min_frequency: int = 2,
              field_keys: Iterable[str] = DEFAULT_FIELDS):
    paths = [Path(p) for p in corpus_paths]
    if not paths:
        raise ValueError("At least one corpus path is required")
    if vocab_size < 263 or min_frequency < 1:
        raise ValueError("vocab_size must be >=263 and min_frequency positive")
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(path)

    # Deduplicate pre-tokenized byte sequences while retaining corpus frequency.
    sequence_counts: Counter[tuple[int, ...]] = Counter()
    field_counts: Counter[str] = Counter()
    script_counts: Counter[str] = Counter()
    records = 0
    for field, text in _iter_text(paths, field_keys):
        field_counts[field] += 1
        records += 1
        for char in text:
            if char.isspace():
                continue
            name = unicodedata.name(char, "UNKNOWN")
            if "LATIN" in name:
                script_counts["Latin"] += 1
            elif "DEVANAGARI" in name:
                script_counts["Devanagari"] += 1
            elif "TAMIL" in name:
                script_counts["Tamil"] += 1
            elif "BENGALI" in name:
                script_counts["Bengali"] += 1
            elif "TELUGU" in name:
                script_counts["Telugu"] += 1
            elif "KANNADA" in name:
                script_counts["Kannada"] += 1
            elif "MALAYALAM" in name:
                script_counts["Malayalam"] += 1
            elif "GUJARATI" in name:
                script_counts["Gujarati"] += 1
            elif "GURMUKHI" in name:
                script_counts["Gurmukhi"] += 1
            elif "ARABIC" in name:
                script_counts["Arabic"] += 1
            elif name != "UNKNOWN":
                script_counts["Other"] += 1
        sequence_counts.update(_split_bytes(text))
    if not sequence_counts:
        raise ValueError("No usable text found in the supplied corpus")

    sequences = [list(seq) for seq in sequence_counts]
    frequencies = [sequence_counts[tuple(seq)] for seq in sequences]
    vocab = {token: i for i, token in enumerate(SPECIAL_TOKENS)}
    id_to_bytes: dict[int, bytes] = {}
    for byte in range(256):
        token_id = byte + 7
        raw = bytes([byte])
        vocab[raw.hex()] = token_id
        id_to_bytes[token_id] = raw

    pair_counts: Counter[tuple[int, int]] = Counter()
    pair_sequences: dict[tuple[int, int], set[int]] = defaultdict(set)
    pair_versions: Counter[tuple[int, int]] = Counter()
    blocked_pairs: set[tuple[int, int]] = set()
    heap: list[tuple[int, tuple[int, int], int]] = []

    def index_sequence(seq_id: int, sign: int) -> None:
        counts = _adjacent_counts(sequences[seq_id])
        weight = frequencies[seq_id]
        for pair, occurrences in counts.items():
            pair_counts[pair] += sign * weight * occurrences
            if sign > 0:
                pair_sequences[pair].add(seq_id)
            else:
                pair_sequences[pair].discard(seq_id)
            pair_versions[pair] += 1
            if pair_counts[pair] > 0 and pair not in blocked_pairs:
                heapq.heappush(heap, (-pair_counts[pair], pair, pair_versions[pair]))

    for seq_id in range(len(sequences)):
        index_sequence(seq_id, 1)

    merges: list[list[int]] = []
    while len(vocab) < vocab_size and heap:
        neg_frequency, pair, version = heapq.heappop(heap)
        if version != pair_versions[pair] or -neg_frequency != pair_counts[pair]:
            continue
        frequency = -neg_frequency
        if frequency < min_frequency:
            break

        impacted = list(pair_sequences.get(pair, ()))
        if not impacted:
            continue
        merged_bytes = id_to_bytes[pair[0]] + id_to_bytes[pair[1]]
        merged_key = merged_bytes.hex()
        if merged_key in vocab:
            blocked_pairs.add(pair)
            continue
        new_id = len(vocab)
        vocab[merged_key] = new_id
        id_to_bytes[new_id] = merged_bytes
        merges.append([pair[0], pair[1], new_id])

        for seq_id in impacted:
            index_sequence(seq_id, -1)
            sequences[seq_id] = _merge_sequence(sequences[seq_id], pair, new_id)
            index_sequence(seq_id, 1)

        # Keep lazy-deletion heap growth bounded on long training runs.
        if len(heap) > max(100000, len(pair_counts) * 10):
            heap = [(-count, candidate, pair_versions[candidate])
                    for candidate, count in pair_counts.items() if count > 0]
            heapq.heapify(heap)

    payload = {
        "format": "novara-byte-bpe-v2",
        "vocab": vocab,
        "merges": merges,
        "special_tokens": {token: i for i, token in enumerate(SPECIAL_TOKENS)},
        "requested_vocab_size": vocab_size,
        "actual_vocab_size": len(vocab),
        "min_frequency": min_frequency,
        "pretokenization": "unicode-word-punctuation-whitespace-v1",
        "normalization": "NFC-control-filter-v1",
        "training_records": records,
        "field_record_counts": dict(sorted(field_counts.items())),
        "unicode_script_character_counts": dict(sorted(script_counts.items())),
        "input_sources": [{"path": str(path), "sha256": _sha256_path(path)} for path in paths],
    }
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


class NovaraCodec:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self._legacy = False
        self.merge_ranks: dict[tuple[int, int], tuple[int, int]] = {}
        if payload.get("format") == "novara-byte-bpe-v2":
            self.vocab = {bytes.fromhex(key): int(value) for key, value in payload["vocab"].items() if key not in SPECIAL_TOKENS}
            self.id_to_bytes = {idx: token for token, idx in self.vocab.items()}
            self.special_ids = {key: int(value) for key, value in payload["special_tokens"].items()}
            for rank, (left, right, new_id) in enumerate(payload["merges"]):
                self.merge_ranks[(left, right)] = (rank, new_id)
            self.vocab_size = len(payload["vocab"])
        elif payload.get("format") == "novara-byte-bpe-v1":
            self.vocab = {bytes.fromhex(key): int(value) for key, value in payload["vocab"].items() if key not in SPECIAL_TOKENS}
            self.id_to_bytes = {idx: token for token, idx in self.vocab.items()}
            self.special_ids = {key: int(value) for key, value in payload["special_tokens"].items()}
            for rank, (left_hex, right_hex) in enumerate(payload["merges"]):
                left = self.vocab[bytes.fromhex(left_hex)]
                right = self.vocab[bytes.fromhex(right_hex)]
                merged = bytes.fromhex(left_hex) + bytes.fromhex(right_hex)
                new_id = self.vocab[merged]
                self.merge_ranks[(left, right)] = (rank, new_id)
            self.vocab_size = len(payload["vocab"])
        else:
            try:
                from tokenizers import Tokenizer
            except ImportError as exc:
                raise ValueError("Legacy tokenizer JSON requires optional 'tokenizers' extra; retrain using native format.") from exc
            self._legacy_backend = Tokenizer.from_file(str(self.path))
            self._legacy = True
            legacy_vocab = self._legacy_backend.get_vocab()
            self.vocab_size = len(legacy_vocab)
            self.special_ids = {name: legacy_vocab.get(name) for name in SPECIAL_TOKENS}

        self.pad_id = self.special_ids.get("[PAD]")
        self.unknown_id = self.special_ids.get("[UNK]")
        self.bos_id = self.special_ids.get("[BOS]")
        self.eos_id = self.special_ids.get("[EOS]")
        self.sep_id = self.special_ids.get("[SEP]")
        self.user_id = self.special_ids.get("[USER]")
        self.assistant_id = self.special_ids.get("[ASSISTANT]")

    def _encode_piece(self, piece: str) -> list[int]:
        raw = piece.encode("utf-8")
        tokens = [byte + 7 for byte in raw]
        if len(tokens) < 2 or not self.merge_ranks:
            return tokens
        previous = [i - 1 for i in range(len(tokens))]
        following = [i + 1 for i in range(len(tokens))]
        following[-1] = -1
        alive = [True] * len(tokens)
        queue = []

        def push(left_index: int) -> None:
            right_index = following[left_index]
            if right_index < 0 or not alive[left_index] or not alive[right_index]:
                return
            merged = self.merge_ranks.get((tokens[left_index], tokens[right_index]))
            if merged is not None:
                heapq.heappush(queue, (merged[0], left_index, right_index, merged[1]))

        for i in range(len(tokens) - 1):
            push(i)
        while queue:
            rank, left, right, new_id = heapq.heappop(queue)
            if not alive[left] or not alive[right] or following[left] != right:
                continue
            current = self.merge_ranks.get((tokens[left], tokens[right]))
            if current is None or current != (rank, new_id):
                continue
            tokens[left] = new_id
            alive[right] = False
            nxt = following[right]
            following[left] = nxt
            if nxt >= 0:
                previous[nxt] = left
            before = previous[left]
            if before >= 0:
                push(before)
            push(left)
        result = []
        cursor = 0
        while cursor >= 0:
            if alive[cursor]:
                result.append(tokens[cursor])
            cursor = following[cursor]
        return result

    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        if self._legacy:
            return self._legacy_backend.encode(text, add_special_tokens=add_special_tokens).ids
        text = normalize_text(text)
        ids = [self.bos_id] if add_special_tokens and self.bos_id is not None else []
        for match in _PRETOKEN_RE.finditer(text):
            ids.extend(self._encode_piece(match.group(0)))
        if add_special_tokens and self.eos_id is not None:
            ids.append(self.eos_id)
        return ids

    def decode(self, ids: list[int], skip_special_tokens: bool = True) -> str:
        if self._legacy:
            return self._legacy_backend.decode(ids, skip_special_tokens=skip_special_tokens)
        special_values = set(self.special_ids.values())
        data = bytearray()
        for token_id in ids:
            if token_id in special_values:
                if not skip_special_tokens:
                    token = next((key for key, value in self.special_ids.items() if value == token_id), "")
                    data.extend(token.encode("utf-8"))
            elif token_id in self.id_to_bytes:
                data.extend(self.id_to_bytes[token_id])
            else:
                raise ValueError(f"Unknown token ID: {token_id}")
        return data.decode("utf-8", errors="replace")