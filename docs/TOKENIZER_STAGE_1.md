# AM NOVARA Tokenizer — Stage 1

Stage 1 implements the native tokenizer core in pure Python. The trainer does
not import or call Hugging Face Tokenizers. It writes a NOVARA-owned JSON
format with byte vocabulary, merge ranks, and special-token IDs.

## Eight completed engineering components

1. Architecture: byte-level BPE with whitespace-preserving pre-tokenization.
2. Preprocessing: UTF-8 input handling and TXT/MD/JSONL/CSV/TSV ingestion.
3. Byte encoder: every possible byte is represented, so Unicode text is
   reversible without a language-specific alphabet.
4. Vocabulary builder: seven reserved IDs followed by all 256 byte IDs.
5. Pair-frequency engine: corpus-frequency-weighted adjacent-pair counts.
6. Merge trainer: repeatedly selects the most frequent eligible pair.
7. Special tokens: PAD, UNK, BOS, EOS, SEP, USER, ASSISTANT.
8. ID manager: deterministic IDs and persisted vocabulary/merge definitions.

## File format

New native files use `novara-byte-bpe-v1` and contain `vocab`,
`merges`, `special_tokens`, requested/actual vocabulary sizes, and the
pre-tokenization identifier. Each vocabulary key is the hexadecimal byte
sequence represented by that token.

## Compatibility and migration

The loader retains a read-only compatibility path for older
Hugging Face Tokenizers JSON files. That path imports the optional
`legacy-tokenizer` extra only when opening a legacy file. New tokenizer
training never uses that dependency. Existing tokenizer files are not
rewritten by Stage 1.

## Known limits

- Stage 1 is a functional native core, not a final multilingual vocabulary.
- Unicode round-trip is supported at the byte level; language-specific
  evaluation and corpus balancing belong to Stage 2.
- The current trainer recomputes pair counts each merge. This is simple and
  auditable, but large-corpus/32K training needs performance benchmarking
  and likely an incremental pair-count optimization.
- The sandbox currently lacks pytest and PyTorch, so a full project test
  suite cannot be reported as passing here. Python syntax compilation and
  source diff checks are available; runtime tests must run in the project
  training environment.