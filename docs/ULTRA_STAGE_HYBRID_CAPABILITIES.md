# AM NOVARA — Ultra Stage: Hybrid Capabilities

## Goal
Expand NOVARA into a multilingual, coding, reasoning, research, and multimodal orchestration system without pretending a small decoder-only model can perform every modality by itself.

## Core and specialist split
The independently initialized 42M decoder remains the language core. It can learn to understand requests, produce text, plan bounded tasks, and coordinate specialist backends after it is trained and evaluated.

Specialist components are separate:
- Vision understanding: pinned image encoder + trained NOVARA projector.
- Image generation: separately selected image-generation model/backend.
- Video understanding: frame encoder, optional audio encoder, temporal aggregation.
- Video generation: separately selected video-generation model/backend.
- Audio understanding: pinned audio encoder or ASR backend + trained adapter.
- Coding and app development: code-focused instruction tuning, retrieval, and build/test evaluation. Generated code remains untrusted and is never auto-run.

## Existing foundations
The repository already contains a code-prompt helper, safe arithmetic and text-stat tools, local retrieval, multimodal feature projectors, a video feature slot, and manifest validation. These are interfaces/scaffolds, not trained capability models.

The new registry and router provide deterministic routing metadata. They do not invoke providers or claim any external model is installed. Every route reports ready_to_execute=false until a real backend and capability-specific evaluation are implemented.

## Data workstreams
Keep each domain separately manifested and reviewed:
1. English/Hindi/Marathi and Roman Hinglish language data.
2. Code and software engineering instruction data.
3. Math and reasoning problems with answer verification.
4. Research/knowledge documents with source attribution and date metadata.
5. Image-text pairs with image rights and caption/alt-text quality review.
6. Video samples with frame sampling, audio alignment, and source rights.
7. Speech/audio data with speaker consent and dataset-specific rights review.

Preserve language, script, source, revision, license, split, content hash, and processing metadata. Do not merge domains into one undifferentiated corpus. A permissive dataset-card package license alone does not clear underlying third-party content.

## Colab execution order
1. Pull the updated repository.
2. Run the Python unit tests.
3. Run the capability-router smoke check.
4. Continue Sangraha Verified sample QA by reading fields inside raw_row; this remains sample-only provenance review.
5. Do not create training splits or start pretraining until qualified source approvals and human duplicate-review sign-off are recorded.

## Acceptance criteria
- Registry covers each declared capability and reports its true readiness state.
- Router rejects unknown capabilities and malformed tasks.
- Image/video/audio routes explicitly require specialist backends.
- No API key or provider secret is stored in the repository.
- Existing training gates remain fail-closed.
