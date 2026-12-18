# Authoritative B.C. Indigenous Language Test Corpora

These datasets are archived from the B.C. Government's open-source [`bcgov/inclusive-names-service`](https://github.com/bcgov/inclusive-names-service/tree/main/docs/test_data) repository (backing the [B.C. Government DevHub — Indigenous Languages in Systems](https://developer.gov.bc.ca/docs/default/component/indigenous-languages-in-systems) guide) to drive Phase 6 HarfBuzz shaping regression tests in [`../test_regression.py`](../test_regression.py):

| File | Origin | Used For |
| --- | --- | --- |
| `fpcc_graphemes.csv` | First Peoples' Cultural Council (`unicode-resources`) | Real multi-codepoint B.C. Indigenous graphemes |
| `graphemes_by_language.csv` | First Peoples' Cultural Council (`unicode-resources`) | Per-language graphemes in both NFC and NFD normalization forms |
| `keyboard_graphemes.csv` | FirstVoices Keyboards | Real keyboard output sequences |
| `bcgnis_nonascii.csv` | B.C. Geographic Warehouse (`GNS_GEOGRAPHICAL_NAMES_SP`) | Real B.C. Indigenous & accented geographical place names |
| `community_locations.csv` | B.C. Geographic Warehouse (`FN_COMMUNITY_LOCATIONS_SP`) | Real B.C. First Nations community & language-group names |
| `maskwacis_cree.csv` | FirstVoices (Maskwacis Cree) | Real Unified Canadian Aboriginal Syllabics phrases |
