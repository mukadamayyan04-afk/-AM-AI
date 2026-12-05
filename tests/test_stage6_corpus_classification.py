import pytest

from novara.training.pretrain import validate_corpus_classification


def test_production_requires_finalization_evidence():
    with pytest.raises(ValueError, match="finalization evidence"):
        validate_corpus_classification({"corpus_classification": "production"})


def test_approved_production_corpus_is_admitted():
    assert validate_corpus_classification({
        "corpus_classification": "production",
        "finalization_status": "approved",
    }) == "production"


def test_pilot_corpus_requires_explicit_override():
    manifest = {"corpus_classification": "pilot"}
    with pytest.raises(ValueError, match="Pilot corpus blocked"):
        validate_corpus_classification(manifest)
    assert validate_corpus_classification(manifest, allow_pilot_corpus=True) == "pilot"


def test_unclassified_corpus_is_blocked():
    with pytest.raises(ValueError, match="must be finalized"):
        validate_corpus_classification({})
