# AM NOVARA — Stages 15–16

## Stage 15: supervised instruction fine-tuning
- Supports single-turn instruction/prompt/response records and multi-turn messages conversations.
- Formats user, assistant and optional system turns using NOVARA's own special-token IDs.
- Applies causal next-token shifting and masks user/system text plus the assistant role marker; assistant content and EOS targets are supervised.
- Writes a JSONL training set and a manifest with kept/skipped counts and supervised-token accounting.
- SFT trainer validates tokenizer/model vocabulary agreement, checks for non-empty assistant targets and finite loss, clips gradients, logs metrics and saves resumable checkpoints.
- --require-cuda prevents an explicitly GPU-intended SFT run from silently falling back to CPU.

Example preparation:
python -m novara.training.sft_data --input data/instructions.jsonl --tokenizer tokenizers/novara_tokenizer_32k.json --output data/sft/train.jsonl

Example training:
python -m novara.training.sft --config configs/novara-base-42m.json --train-jsonl data/sft/train.jsonl --tokenizer tokenizers/novara_tokenizer_32k.json --output-dir runs/novara-sft --max-steps 500 --require-cuda

## Stage 16: multimodal feature integration
- Existing image and audio feature projectors retained.
- Added a video feature projector accepting externally encoded frame features shaped [batch, frames, feature_dim].
- Added learned video modality identity and frame-position embeddings to preserve frame order.
- Multimodal bridge combines video, image, audio and text embeddings within the configured context limit.
- Manifest validator recognizes video and audio-video records, checks referenced files and blocks path traversal.

## Boundaries
- This project implements adapters and interfaces for externally encoded features. It does not yet decode JPEG/PNG, WAV/MP3 or MP4, nor does it include trained vision/audio/video encoders.
- No visual recognition, speech understanding, transcription, video understanding or multimodal capability is claimed until encoders are selected, licensed data is acquired, and the combined system is trained and evaluated.
- SFT code/tests use tiny synthetic fixtures for engineering verification, not a production conversation corpus.
- Full-scale SFT is gated on an actual trained base checkpoint, the final compatible tokenizer, reviewed instruction data and a suitable GPU.