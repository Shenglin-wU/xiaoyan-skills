"""screen-vision: marks, answer parsing, ranking and coordinates, with a fake `ask`.

Nothing here calls a network or AI service, and nothing clicks or types: the vision
model is a function written in the test, and the Gemini helper talks to a stand-in
urlopen."""

from __future__ import annotations

import io
import json
import urllib.error

import pytest
from PIL import Image

import screen_vision as sv
from screen_vision import coordinates, dpi, locator


def _png(w=800, h=600, color="white") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (w, h), color).save(out, format="PNG")
    return out.getvalue()


MARKS = [{"bounds": [10, 10, 110, 40], "name": "搜尋"},
         {"bounds": [200, 300, 260, 330], "name": ""},
         {"bounds": [400, 500, 520, 540], "name": "登入"}]


# ---- numbered marks (Set-of-Mark) --------------------------------------------------------

def test_the_marked_answer_uses_the_controls_own_box():
    seen = []

    def ask(prompt, png):
        seen.append((prompt, png))
        return json.dumps({"page_type": "search", "clickable_targets": [
            {"mark": 2, "label": "放大鏡圖示", "role": "button", "confidence": 0.9},
            {"mark": 9, "label": "不存在的框"},
            {"bounds": [500, 500, 600, 600], "label": "沒框的按鈕", "role": "button"}]})

    obs = sv.observe(_png(), ask, marks=MARKS, goal="搜尋")
    assert obs["reason"] == "ok_marked" and len(seen) == 1 and "編號" in seen[0][0]
    assert seen[0][1][:8] == b"\x89PNG\r\n\x1a\n"                         # the model gets a PNG
    first = obs["clickable_targets"][0]
    assert first["bounds"] == [200, 300, 260, 330] and first["label"] == "放大鏡圖示"
    assert first["marked"] and first["id"] == "mark:002"
    assert obs["clickable_targets"][1]["bounds"] == [400, 300, 480, 360]   # 0-1000 -> pixels
    assert not obs["clickable_targets"][1]["marked"]
    assert len(obs["clickable_targets"]) == 2                                # mark 9 dropped
    assert obs["marks_used"] == 3


def test_a_mark_with_no_label_takes_the_controls_name():
    ask = lambda p, png: '{"clickable_targets":[{"mark":3}]}'
    obs = sv.observe(_png(), ask, marks=MARKS)
    assert obs["clickable_targets"][0]["label"] == "登入"


def test_an_unusable_marked_answer_falls_back_to_the_plain_look():
    calls = []

    def ask(prompt, png):
        calls.append(prompt)
        if "編號" in prompt:
            return "我看不太出來"
        return json.dumps({"page_type": "x", "clickable_targets": [
            {"label": "按鈕", "bounds": [0, 0, 500, 500]}]})

    obs = sv.observe(_png(), ask, marks=MARKS)
    assert len(calls) == 2 and obs["reason"] == "ok"
    assert obs["clickable_targets"][0]["bounds"] == [0, 0, 400, 300]


def test_too_few_marks_means_the_plain_look():
    calls = []
    sv.observe(_png(), lambda p, png: calls.append(p) or "{}", marks=MARKS[:2])
    assert len(calls) == 1 and "編號" not in calls[0]


def test_marks_without_four_number_bounds_are_ignored():
    calls = []
    bad = [{"bounds": [1, 2, 3]}, {"bounds": ["a", 0, 1, 1]}, {"name": "x"}] + MARKS[:2]
    sv.observe(_png(), lambda p, png: calls.append(p) or "{}", marks=bad)
    assert "編號" not in calls[0]                       # only two usable marks left


def test_numbers_are_drawn_on_the_shot():
    out = Image.open(io.BytesIO(sv.draw_marks(_png(), MARKS)))
    assert out.size == (800, 600)
    assert out.getpixel((10, 25)) != (255, 255, 255)    # the box edge is there
    assert out.getpixel((60, 25)) == (255, 255, 255)    # inside the box is untouched


def test_drawing_on_something_that_is_not_a_picture_gives_none():
    assert sv.draw_marks(b"not a picture", MARKS) is None


def test_marks_are_converted_from_screen_to_screenshot_pixels():
    controls = [
        {"role": "button", "name": "發佈", "bounds": [1100, 700, 1200, 740], "visible": True},
        {"role": "text", "name": "說明", "bounds": [1000, 600, 1300, 620], "visible": True},
        {"role": "link", "name": "x", "bounds": [1000, 600, 1003, 603], "visible": True}]
    cap = {"origin": (1000, 500), "size": (800, 600), "image_size": (400, 300)}
    assert sv.marks_for(controls, cap) == [
        {"bounds": [50, 100, 100, 120], "name": "發佈", "role": "button"}]


def test_marks_skip_hidden_controls_clip_to_the_picture_and_sort_by_rows():
    controls = [
        {"role": "Button", "name": "下", "bounds": [10, 300, 60, 330]},
        {"role": "link", "name": "隱藏", "bounds": [10, 10, 60, 40], "visible": False},
        {"role": "button", "name": "右上", "bounds": [700, 5, 900, 40]},
        {"role": "button", "name": "左上", "bounds": [10, 8, 60, 40]}]
    cap = {"origin": (0, 0), "size": (800, 600), "image_size": (800, 600)}
    marks = sv.marks_for(controls, cap)
    assert [m["name"] for m in marks] == ["左上", "右上", "下"]
    assert marks[1]["bounds"] == [700, 5, 799, 40]       # clipped at the right edge


def test_marks_with_unusable_geometry_are_empty():
    assert sv.marks_for([{"role": "button", "bounds": [0, 0, 50, 50]}], {}) == []
    assert sv.marks_for([{"role": "button", "bounds": [0, 0, 50, 50]}],
                        {"origin": (0, 0), "size": (0, 0), "image_size": (10, 10)}) == []


def test_marks_are_capped():
    controls = [{"role": "button", "name": str(i), "bounds": [i * 10, 0, i * 10 + 9, 9]}
                for i in range(80)]
    cap = {"origin": (0, 0), "size": (1000, 100), "image_size": (1000, 100)}
    assert len(sv.marks_for(controls, cap)) == 60


# ---- reading the plain answer ------------------------------------------------------------

def test_parse_answer_reads_the_json_inside_other_text():
    text = ('亂碼前綴 {"page_type":"search_results","clickable_targets":'
            '[{"id":"visual:001","label":"第一首","role":"video_result","bounds":[1,2,3,4],'
            '"confidence":0.94,"is_ad":false,"visible":true}],'
            '"player_state":{"visible":false,"playing":false}} 後綴')
    p = sv.parse_answer(text)
    assert p["page_type"] == "search_results"
    assert p["clickable_targets"][0]["bounds"] == [1, 2, 3, 4]
    assert p["clickable_targets"][0]["confidence"] == 0.94
    assert p["player_state"] == {"visible": False, "playing": False}


def test_parse_answer_on_garbage_is_empty_not_an_error():
    for text in ("", "沒有 JSON", "{壞掉的 json", "[1, 2]", None):
        p = sv.parse_answer(text)
        assert p["page_type"] == "unknown" and p["clickable_targets"] == []


def test_parse_answer_fills_defaults_and_drops_bad_boxes():
    p = sv.parse_answer('{"clickable_targets":[{"label":"a","bounds":[1,2,"x",4],'
                        '"confidence":"高"}, "not a dict", {"label":"b"}]}')
    a, b = p["clickable_targets"]
    assert a["id"] == "visual:000" and a["bounds"] is None and a["confidence"] == 0.0
    assert b["id"] == "visual:002" and b["visible"] is True and b["is_ad"] is False


def test_plain_boxes_come_back_in_screenshot_pixels():
    ask = lambda p, png: ('{"page_type":"x","clickable_targets":[{"id":"v","role":"button",'
                          '"bounds":[400,500,600,620],"confidence":0.9}],"player_state":{}}')
    obs = sv.observe(_png(1696, 1026), ask, goal="press")
    assert obs["clickable_targets"][0]["bounds"] == [678, 513, 1018, 636]
    assert "0 到 1000" in sv.PROMPT


def test_observe_takes_a_path_and_a_jpeg(tmp_path):
    p = tmp_path / "shot.jpg"
    Image.new("RGB", (100, 50), "white").save(p, format="JPEG")
    got = []
    obs = sv.observe(str(p), lambda prompt, png: got.append(png) or
                     '{"clickable_targets":[{"bounds":[0,0,1000,1000],"confidence":1}]}')
    assert got[0][:8] == b"\x89PNG\r\n\x1a\n"           # converted to PNG before sending
    assert obs["clickable_targets"][0]["bounds"] == [0, 0, 100, 50]


def test_observe_takes_a_pil_image():
    obs = sv.observe(Image.new("RGB", (10, 10)), lambda p, png: '{"clickable_targets":[]}')
    assert obs["available"] is True and obs["clickable_targets"] == []


def test_the_goal_is_in_the_question():
    got = []
    sv.observe(_png(), lambda p, png: got.append(p) or "{}", goal="打開設定")
    assert "打開設定" in got[0]


def test_an_unreadable_screenshot_is_said():
    obs = sv.observe(b"\x89PNG\r\n", lambda p, png: "{}")
    assert obs["available"] is False and obs["reason"].startswith("no_screenshot")


def test_a_failing_model_is_reported_never_raised():
    def ask(p, png):
        raise urllib.error.HTTPError("u", 401, "bad key", {}, None)

    obs = sv.observe(_png(), ask)
    assert obs["available"] is False and obs["reason"] == "vision_call_failed"
    assert obs["error"]["reason"] == "invalid_key" and obs["clickable_targets"] == []


def test_an_empty_answer_is_vision_call_failed():
    obs = sv.observe(_png(), lambda p, png: "")
    assert obs["available"] is False and obs["reason"] == "vision_call_failed"


# ---- loading ---------------------------------------------------------------------------------

def test_is_loading_reads_the_yes_no_and_never_raises():
    assert sv.is_loading(_png(), lambda p, png: '{"loading": true}') is True
    assert sv.is_loading(_png(), lambda p, png: '{"loading": false}') is False
    assert sv.is_loading(_png(), lambda p, png: "不知道") is False

    def broken(p, png):
        raise RuntimeError("down")

    assert sv.is_loading(_png(), broken) is False


def test_waits_out_loading_then_uses_the_ready_frame():
    caps = iter(["skeleton1", "skeleton2", "loaded"])
    waits = {"n": 0}
    cap = sv.capture_until_ready(lambda: next(caps), lambda c: c.startswith("skeleton"),
                                 max_waits=3, wait_fn=lambda: waits.__setitem__("n", waits["n"] + 1))
    assert cap == "loaded" and waits["n"] == 2


def test_waiting_is_bounded():
    caps = iter([f"skel{i}" for i in range(10)])
    waits = {"n": 0}
    sv.capture_until_ready(lambda: next(caps), lambda c: True, max_waits=2,
                           wait_fn=lambda: waits.__setitem__("n", waits["n"] + 1))
    assert waits["n"] == 2


def test_a_ready_first_frame_does_not_wait():
    waits = {"n": 0}
    cap = sv.capture_until_ready(lambda: "loaded", lambda c: False,
                                 wait_fn=lambda: waits.__setitem__("n", waits["n"] + 1))
    assert cap == "loaded" and waits["n"] == 0


# ---- choosing a target -----------------------------------------------------------------------

TARGETS = [
    {"id": "a", "role": "ad", "confidence": 0.99, "bounds": [0, 0, 10, 10]},
    {"id": "s", "role": "shorts_result", "confidence": 0.9, "bounds": [0, 0, 10, 10]},
    {"id": "d", "role": "video_result", "is_dead": True, "confidence": 0.9, "bounds": [0, 0, 10, 10]},
    {"id": "v1", "role": "video_result", "confidence": 0.8, "bounds": [10, 20, 30, 40]},
    {"id": "v2", "role": "video_result", "confidence": 0.95, "bounds": [0, 0, 10, 10]},
]


def test_select_target_excludes_ads_shorts_dead_and_rejected():
    assert sv.select_target(TARGETS, prefer_roles=("video_result",))["id"] == "v2"
    assert sv.select_target(TARGETS, prefer_roles=("video_result",),
                            rejected_ids={"v2"})["id"] == "v1"
    assert sv.click_point({"bounds": [10, 20, 30, 40]}) == (20, 30)


def test_shorts_can_be_allowed():
    only = [{"id": "s", "role": "shorts", "confidence": 0.9}]
    assert sv.select_target(only) is None
    assert sv.select_target(only, exclude_shorts=False)["id"] == "s"


def test_low_confidence_gives_no_target_never_a_guess():
    low = [{"id": "x", "role": "video_result", "confidence": 0.2, "visible": True,
            "bounds": [0, 0, 4, 4]}]
    assert sv.select_target(low, prefer_roles=("video_result",)) is None
    assert sv.select_target(low, min_confidence=0.1)["id"] == "x"


def test_preferred_roles_rank_first_in_their_order():
    ts = [{"id": "l", "role": "link", "confidence": 0.99},
          {"id": "b", "role": "button", "confidence": 0.6},
          {"id": "i", "role": "input", "confidence": 0.7}]
    assert [t["id"] for t in sv.rank(ts, prefer_roles=("button", "input"))] == ["b", "i", "l"]


def test_experience_moves_a_target_that_failed_before_down():
    ts = [{"id": "x", "role": "button", "confidence": 0.9},
          {"id": "y", "role": "button", "confidence": 0.85}]
    assert sv.select_target(ts)["id"] == "x"
    assert sv.select_target(ts, experience=lambda t: -0.5 if t["id"] == "x" else 0.0)["id"] == "y"


def test_rejected_targets_accumulate():
    r = sv.RejectedTargets()
    r.reject("x")
    r.reject("y")
    r.reject("")
    assert r.ids == {"x", "y"}


def test_click_point_uses_a_center_when_there_is_no_box():
    assert locator.click_point({"center": [5, 6]}) == (5, 6)
    assert locator.click_point({}) is None


# ---- screenshot -> screen ------------------------------------------------------------------

def test_a_window_capture_maps_back_to_the_screen():
    assert sv.map_point(50, 60, capture_origin=(300, 200), capture_size=(1000, 800),
                        image_size=(1000, 800)) == (350, 260)


def test_the_point_follows_the_chosen_target():
    cap = {"origin": (100, 100), "size": (800, 600), "image_size": (800, 600)}
    p1 = sv.screen_point({"bounds": [10, 10, 30, 30]}, cap)
    p2 = sv.screen_point({"bounds": [400, 300, 420, 320]}, cap)
    assert p1 == (120, 120) and p2 == (510, 410)


def test_a_shrunk_picture_is_scaled_back_up():
    # A 1600x1200 window region sent to the model as an 800x600 picture.
    cap = {"origin": (0, 0), "size": (1600, 1200), "image_size": (800, 600)}
    assert sv.screen_point([400, 300], cap) == (800, 600)


def test_a_monitor_left_of_the_primary_has_a_negative_origin():
    cap = {"origin": (-1920, 0), "size": (1920, 1080), "image_size": (1920, 1080)}
    assert sv.screen_point([100, 50], cap) == (-1820, 50)


def test_no_geometry_is_the_identity():
    assert sv.screen_point([7, 8], {}) == (7, 8)
    assert sv.screen_point([7, 8]) == (7, 8)
    assert sv.screen_point({}, {}) is None
    assert coordinates.bounds_center([0, 0, 10]) is None


def test_the_whole_flow_from_answer_to_screen_point():
    # A window at (200, 100), captured at full size; the model answers by mark number.
    cap = {"origin": (200, 100), "size": (800, 600), "image_size": (800, 600)}
    controls = [{"role": "button", "name": n, "bounds": [b[0] + 200, b[1] + 100, b[2] + 200, b[3] + 100]}
                for n, b in (("搜尋", [10, 10, 110, 40]), ("設定", [600, 10, 700, 40]),
                             ("登出", [600, 500, 700, 540]))]
    marks = sv.marks_for(controls, cap)
    obs = sv.observe(_png(), lambda p, png: '{"clickable_targets":[{"mark":2,"confidence":0.9}]}',
                     marks=marks, goal="打開設定")
    target = sv.select_target(obs["clickable_targets"])
    assert target["label"] == "設定"
    assert sv.screen_point(target, cap) == (850, 125)


# ---- DPI -----------------------------------------------------------------------------------

def test_scale_factors():
    assert dpi.scale_factor(96) == 1.0 and dpi.scale_factor(144) == 1.5
    assert dpi.scale_factor(0) == 1.0
    assert dpi.to_physical(100, 200, 120) == (125, 250)
    assert dpi.to_logical(150, 300, 144) == (100, 200)


def test_off_windows_the_dpi_calls_answer_honestly(monkeypatch):
    monkeypatch.setattr(dpi.sys, "platform", "linux")
    assert dpi.process_dpi_aware() is False
    assert dpi.awareness() is None
    assert dpi.dpi_for_window(1) == 96
    assert dpi.prepare_process() == {"before": None, "after": None, "ok": True,
                                     "skipped": "not_windows"}


def test_off_windows_a_window_capture_is_refused(monkeypatch):
    from screen_vision import capture

    monkeypatch.setattr(capture.sys, "platform", "linux")
    assert capture.capture_window(1) == {"ok": False, "reason": "not_windows"}
    assert capture.window_rect(1) is None


# ---- errors --------------------------------------------------------------------------------

@pytest.mark.parametrize("exc,reason", [
    (urllib.error.HTTPError("u", 401, "bad key", {}, None), "invalid_key"),
    (urllib.error.HTTPError("u", 403, "forbidden", {}, None), "invalid_key"),
    (urllib.error.HTTPError("u", 429, "slow down", {}, None), "quota"),
    (RuntimeError("Your credit balance is too low"), "insufficient_balance"),
    (sv.NoTextAnswer("no_text finish_reason=MAX_TOKENS"), "empty_vision_response"),
    (ConnectionResetError("reset"), "vision_sdk_or_transport_error"),
])
def test_errors_are_classified(exc, reason):
    out = sv.classify_vision_error(exc)
    assert out["reason"] == reason and out["message"].startswith("讀圖失敗")


# ---- the optional Gemini helper (with a stand-in urlopen; no network) ----------------------

class _Answer:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps(self.body).encode()


def _text(t):
    return {"candidates": [{"content": {"parts": [{"text": t}]}}]}


def test_gemini_ask_sends_the_picture_and_keeps_the_key_out_of_the_url(monkeypatch):
    sent = []

    def fake(req, *a, **k):
        sent.append(req)
        return _Answer(_text('{"clickable_targets":[]}'))

    monkeypatch.setattr("urllib.request.urlopen", fake)
    ask = sv.gemini_ask("SECRET-KEY", "some-vision-model")
    assert ask("問題", b"PNGBYTES") == '{"clickable_targets":[]}'
    req = sent[0]
    assert "SECRET-KEY" not in req.full_url and "some-vision-model" in req.full_url
    assert req.get_header("X-goog-api-key") == "SECRET-KEY"
    body = json.loads(req.data)
    parts = body["contents"][0]["parts"]
    assert parts[0]["text"] == "問題" and parts[1]["inline_data"]["mime_type"] == "image/png"


def test_gemini_ask_retries_an_empty_answer_once(monkeypatch):
    calls = {"n": 0}

    def fake(req, *a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            return _Answer({"candidates": [{"content": {"parts": []}, "finishReason": "MAX_TOKENS"}]})
        return _Answer(_text("讀到了"))

    monkeypatch.setattr("urllib.request.urlopen", fake)
    assert sv.gemini_ask("k", "m")("p", b"x") == "讀到了" and calls["n"] == 2


def test_gemini_ask_empty_twice_raises_and_observe_says_why(monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen", lambda req, *a, **k: _Answer(
        {"candidates": [{"content": {"parts": []}, "finishReason": "MAX_TOKENS"}]}))
    ask = sv.gemini_ask("k", "m")
    with pytest.raises(sv.NoTextAnswer):
        ask("p", b"x")
    obs = sv.observe(_png(), ask)
    assert obs["error"]["reason"] == "empty_vision_response"


def test_gemini_ask_retries_a_passing_server_error(monkeypatch):
    calls = {"n": 0}

    def fake(req, *a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise urllib.error.HTTPError("u", 503, "overloaded", {}, None)
        return _Answer(_text("ok"))

    monkeypatch.setattr("urllib.request.urlopen", fake)
    assert sv.gemini_ask("k", "m")("p", b"x") == "ok" and calls["n"] == 2


def test_gemini_ask_does_not_retry_a_bad_key(monkeypatch):
    calls = {"n": 0}

    def fake(req, *a, **k):
        calls["n"] += 1
        raise urllib.error.HTTPError("u", 401, "bad key", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", fake)
    with pytest.raises(urllib.error.HTTPError):
        sv.gemini_ask("k", "m")("p", b"x")
    assert calls["n"] == 1


def test_gemini_ask_needs_a_key_and_a_model():
    with pytest.raises(ValueError):
        sv.gemini_ask("", "m")
    with pytest.raises(ValueError):
        sv.gemini_ask("k", "")
