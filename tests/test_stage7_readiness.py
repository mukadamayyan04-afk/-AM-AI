import json

from novara.readiness import build_readiness_report


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_current_empty_registers_are_not_ready(tmp_path):
    review = _write(tmp_path / "review.json", {
        "schema_version": 2,
        "dataset_revision": "rev",
        "train_sha256": "a" * 64,
        "validation_sha256": "b" * 64,
        "audit_evidence": {
            "dataset_revision": "rev",
            "train_sha256": "a" * 64,
            "validation_sha256": "b" * 64,
            "candidate_pairs": 314,
        },
        "decisions": [],
    })
    pre = _write(tmp_path / "pre.json", {"schema_version": 1, "approvals": []})
    sft = _write(tmp_path / "sft.json", {"schema_version": 1, "approvals": []})

    report = build_readiness_report(
        review_register=review,
        pretraining_rights=pre,
        sft_rights=sft,
        expected_review_total=314,
    )

    assert report["overall_status"] == "not_ready"
    assert report["human_duplicate_review"]["reviewed"] == 0
    assert report["human_duplicate_review"]["structurally_valid"] is False
    assert report["rights_registers"]["pretraining_approval_records_present"] == 0
    assert report["rights_registers"]["sft_approval_records_present"] == 0
    assert report["gates"]["ready_to_start_base_training"] is False
    assert report["gates"]["ready_to_start_sft"] is False
    assert report["gates"]["ready_for_release"] is False


def test_gpu_report_requires_real_cuda_device(tmp_path):
    review = _write(tmp_path / "review.json", {
        "schema_version": 2,
        "dataset_revision": "rev",
        "train_sha256": "a" * 64,
        "validation_sha256": "b" * 64,
        "audit_evidence": {
            "dataset_revision": "rev",
            "train_sha256": "a" * 64,
            "validation_sha256": "b" * 64,
            "candidate_pairs": 0,
        },
        "decisions": [],
    })
    pre = _write(tmp_path / "pre.json", {"schema_version": 1, "approvals": []})
    sft = _write(tmp_path / "sft.json", {"schema_version": 1, "approvals": []})
    gpu = _write(tmp_path / "gpu.json", {
        "ready_for_gpu_training": True,
        "runtime": {"cuda_available": True, "devices": []},
    })

    report = build_readiness_report(
        review_register=review,
        pretraining_rights=pre,
        sft_rights=sft,
        gpu_preflight_report=gpu,
        expected_review_total=0,
    )

    assert report["gpu_environment"]["verified_cuda_device"] is False
    assert report["gates"]["ready_to_start_base_training"] is False
