import pytest
from main import check_dup, filtering


def test_check_dup():
    payers = [
        {"account": "15211", "period": "092020"},
        {"account": "15211", "period": "092020"},
        {"account": "15211", "period": "102020"},
        {"account": "24121", "period": "092020"},
        {"account": "15212", "period": "092020"},
        {"account": "24121", "period": "092020"},
        {"account": "24121", "period": "092010"}
    ]

    results = check_dup(payers)

    assert len(results) == 2
    assert "15211_092020" in results
    assert "24121_092020" in results


def test_filtering_duplicates():
    payers = [
        {"account": "15211", "period": "092020", "amount": "150"},
        {"account": "15211", "period": "092020", "amount": "140"},
        {"account": "15211", "period": "102020", "amount": "130"},
        {"account": "24121", "period": "092020", "amount": "120"},
        {"account": "15212", "period": "092020", "amount": "110"},
        {"account": "24121", "period": "092020", "amount": "100"},
        {"account": "24121", "period": "092010", "amount": "10"}
    ]
    
    blacklist = {"15211_092020", "24121_092020"}

    results = filtering(payers, blacklist)
    result_keys = [f"{p['account']}_{p['period']}" for p in results]
    
    assert "15211_092020" not in result_keys
    assert "24121_092020" not in result_keys

    assert len(results) == 3


def test_filtering_period():
    payers = [
        {"account": "15210", "period": "09.2020", "amount": "150"},
        {"account": "15212", "period": "09 2020", "amount": "140"},
        {"account": "15213", "period": "002020", "amount": "130"},
        {"account": "24124", "period": "072005", "amount": "120"},
        {"account": "15215", "period": "25092020", "amount": "110"},
        {"account": "24126", "period": "092020", "amount": "100"},
        {"account": "14127", "period": "132010", "amount": "140"},
        {"account": "34128", "period": "090000", "amount": "80"},
        {"account": "44129", "period": "09201", "amount": "150"}
    ]

    blacklist = {"15211_092020", "24121_092020"}

    results = filtering(payers, blacklist)
    
    assert len(results) == 2


def test_filtering_amount():
    payers = [
        {"account": "15210", "period": "092020", "amount": ""},
        {"account": "15212", "period": "092020", "amount": "0"},
        {"account": "15213", "period": "012020", "amount": "-1"},
        {"account": "24124", "period": "072005", "amount": "0120"},
        {"account": "15215", "period": "092020", "amount": "110.1"},
        {"account": "24126", "period": "092020", "amount": "100.12"},
        {"account": "14127", "period": "112010", "amount": "0.000000001"},
        {"account": "34128", "period": "091998", "amount": "12312312"},
        {"account": "44129", "period": "092011", "amount": "150.1091231"}
    ]

    blacklist = {"15211_092020", "24121_092020"}

    results = filtering(payers, blacklist)

    assert len(results) == 7
    assert payers[0]["account"] in results[0]["account"]