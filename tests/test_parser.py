from altherma_monitor.parsers.x10a import parse_key_value_frame


def test_parse_key_value_frame_known_and_unknown():
    readings = parse_key_value_frame(b"LWT=34.2;PUMP=on;MYSTERY=abc")
    by_key = {r.key: r for r in readings}
    assert by_key["lwt"].value == 34.2
    assert by_key["lwt"].unit == "°C"
    assert by_key["pump"].value is True
    assert by_key["mystery"].value == "abc"
