# NOVARA multimodal data contract

One JSON object per line. Supported modality values: text, image, audio, image_text, audio_text, audio_image_text. Optional text is a string; image and audio are local paths relative to the manifest file. Example:

    {"id":"sample-001","modality":"image_text","image":"images/001.jpg","text":"A red bicycle beside a tree.","source":"dataset-name","license":"LICENSE-ID"}

Record source, version/date, license, consent/rights, preprocessing, language, split, and content hashes in accompanying metadata. Keep train/validation/test media disjoint. Do not include personal or sensitive media without a documented lawful basis and approved handling. The validator checks file references and traversal; it does not certify copyright, consent, quality, or safety.

Vision/audio encoders are external pluggable components. Pin their model version, weights hash, license, preprocessing settings, feature dimension, and runtime requirements. Train NOVARA adapters and decoder on aligned examples before claiming modality understanding. Never report text-only benchmark scores as vision/audio scores.