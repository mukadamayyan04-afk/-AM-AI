# tests/test_stage2_work3_4_intake.py

from novara.data.collect_stage2_work3_4 import ALLOW_CODE_LICENSES, clean_social_text, parse_list


def test_social_text_redacts_handles_urls_emails_and_long_numbers():
    text = clean_social_text("Hi @someone email a@example.com https://example.org/x phone 1234567890")
    assert "@someone" not in text
    assert "a@example.com" not in text
    assert "https://" not in text
    assert "1234567890" not in text
    assert "@USER" in text and "[EMAIL]" in text and "[URL]" in text and "[NUMBER]" in text


def test_hinge_parser_keeps_only_string_variants():
    assert parse_list("['namaste bro', 'kaise ho']") == ["namaste bro", "kaise ho"]
    assert parse_list("not-a-list") == ["not-a-list"]


def test_code_allowlist_is_permissive_only_and_excludes_copyleft():
    assert {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "isc", "unlicense", "cc0-1.0"} == ALLOW_CODE_LICENSES
    assert not ({"gpl-2.0", "gpl-3.0", "agpl-3.0", "lgpl-3.0", "mpl-2.0"} & ALLOW_CODE_LICENSES)