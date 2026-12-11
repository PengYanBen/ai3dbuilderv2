"""License classification tests (acceptance Test B)."""
from backend.licenses.classifier import can_auto_download, classify, commercial_ready


def test_cc0_group_a_commercial():
    d = classify("CC0")
    assert d.group == "A" and d.commercial_use is True and d.attribution_required is False


def test_cc_by_group_a_attribution():
    d = classify("CC BY 4.0")
    assert d.group == "A" and d.commercial_use is True and d.attribution_required is True


def test_cc_by_sa_group_c_special():
    d = classify("CC BY-SA 4.0")
    assert d.group == "C" and d.share_alike_required is True


def test_cc_by_nc_group_b_noncommercial():
    d = classify("CC BY-NC 4.0")
    assert d.group == "B" and d.commercial_use is False and d.non_commercial_restriction is True


def test_unknown_is_group_d_not_commercial():
    d = classify("Some Unknown License")
    assert d.group == "D" and d.commercial_use is None
    assert commercial_ready(d) is False


def test_empty_is_unknown():
    assert classify(None).group == "D"
    assert classify("").group == "D"


def test_proprietary_group_e():
    d = classify("All Rights Reserved")
    assert d.group == "E"


def test_auto_download_policy():
    assert can_auto_download(classify("CC0"), provider_allows_download=True) is True
    assert can_auto_download(classify("CC BY-SA 4.0"), provider_allows_download=True) is False  # group C
    assert can_auto_download(classify("CC BY-NC 4.0"), provider_allows_download=False) is False
    assert can_auto_download(classify("unknown-xyz"), provider_allows_download=True) is False  # group D
    assert can_auto_download(classify("All Rights Reserved"), provider_allows_download=True) is False
