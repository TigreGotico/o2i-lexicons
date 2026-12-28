import orthography2ipa
import pytest

# The specs of orthography2ipa 11.12 still hold the word lists that this package holds
# (TigreGotico/orthography2ipa#3481), so these tests compare a word with its own copy there.
NEEDS_SPECS_WITHOUT_WORD_LISTS = {
    "test_no_packaged_entry_is_shadowed_by_the_spec", "test_the_default_files_give_the_cited_readings",
    "test_the_build_writes_the_same_bytes_from_any_order", "test_wikipron_and_the_rules_together_refute_a_reading"}


def pytest_collection_modifyitems(items):
    if len(orthography2ipa.get("en-GB").word_exceptions) <= 200:
        return
    for item in items:
        if item.originalname in NEEDS_SPECS_WITHOUT_WORD_LISTS:
            item.add_marker(pytest.mark.xfail(reason="TigreGotico/orthography2ipa#3481", strict=False))
