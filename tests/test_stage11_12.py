import hashlib
from pathlib import Path

from novara.data.indiccorp_intake import _script_ratio
from novara.tokenizer_train import sha256_path
from novara.tokenizer import NovaraTokenizer


def test_indiccorp_script_audit_recognizes_major_scripts():
    assert _script_ratio("यह हिंदी पाठ है", "Devanagari") > 0.8
    assert _script_ratio("தமிழ் மொழி உரை", "Tamil") > 0.8
    assert _script_ratio("ગુજરાતી ભાષા", "Gujarati") > 0.8
    assert _script_ratio("اردو زبان", "Arabic") > 0.8


def test_tokenizer_manifest_hash_is_sha256(tmp_path):
    path = tmp_path / "corpus.txt"
    path.write_text("independent NOVARA tokenizer corpus", encoding="utf-8")
    assert sha256_path(path) == hashlib.sha256(path.read_bytes()).hexdigest()


def test_fresh_tokenizer_exposes_all_chat_special_tokens(tmp_path):
    from novara.bpe import NovaraCodec, train_bpe
    corpus = tmp_path / "corpus.jsonl"
    import json
    corpus.write_text(json.dumps({"text": "Hello नमस्ते ગુજરાતી தமிழ் اردو"}, ensure_ascii=False) + "\n", encoding="utf-8")
    tokenizer_path = tmp_path / "tokenizer.json"
    train_bpe([corpus], tokenizer_path, vocab_size=512, min_frequency=1)
    codec = NovaraCodec(tokenizer_path)
    ids = [codec.pad_id, codec.unknown_id, codec.bos_id, codec.eos_id, codec.sep_id, codec.user_id, codec.assistant_id]
    assert all(token_id is not None for token_id in ids)
    assert len(set(ids)) == 7
    sample = "Hello नमस्ते ગુજરાતી தமிழ் اردو"
    assert codec.decode(codec.encode(sample)) == sample


def test_committed_32k_tokenizer_roundtrips_all_sampled_scripts():
    import json
    import hashlib
    root = Path(__file__).resolve().parents[1]
    tokenizer_path = root / "tokenizers/novara_native_32k.json"
    manifest_path = root / "tokenizers/novara_native_32k.json.manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    codec = NovaraTokenizer(tokenizer_path)
    assert codec.vocab_size == 32000
    assert manifest["actual_vocab_size"] == 32000
    assert hashlib.sha256(tokenizer_path.read_bytes()).hexdigest() == manifest["tokenizer_sha256"]
    ids = [codec.pad_token_id, codec.unk_token_id, codec.bos_token_id, codec.eos_token_id,
           codec.sep_token_id, codec.user_id, codec.assistant_id]
    assert len(set(ids)) == 7 and all(value is not None for value in ids)
    samples = [
        "Hello NOVARA", "মই অসমীয়া ভাষাত লিখিছোঁ।", "আমি বাংলা ভাষায় লিখছি।",
        "હું ગુજરાતી ભાષામાં લખું છું.", "मैं हिंदी भाषा में लिख रहा हूँ।",
        "ನಾನು ಕನ್ನಡ ಭಾಷೆಯಲ್ಲಿ ಬರೆಯುತ್ತಿದ್ದೇನೆ.", "ഞാൻ മലയാളത്തിൽ എഴുതുന്നു.",
        "मी मराठी भाषेत लिहित आहे.", "ਮੈਂ ਪੰਜਾਬੀ ਵਿੱਚ ਲਿਖ ਰਿਹਾ ਹਾਂ।",
        "நான் தமிழில் எழுதுகிறேன்.", "నేను తెలుగులో వ్రాస్తున్నాను.",
        "میں اردو میں لکھ رہا ہوں۔", "Main Roman Hinglish mein likh raha hoon."
    ]
    for sample in samples:
        assert codec.decode(codec.encode(sample)) == sample