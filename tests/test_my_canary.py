"""Tests tự viết cho Bonus B1 (StickyRouter)."""

from lab.canary import StickyRouter


def _find_session_with_bucket(router: StickyRouter, low: int, high: int, prefix: str = "sess") -> str:
    i = 0
    while True:
        sid = f"{prefix}-{i}"
        if low <= router.bucket(sid) < high:
            return sid
        i += 1


def test_sticky_assignment_when_percent_increases():
    """Session đã gán ở mức 5% vẫn giữ cohort cũ khi tăng tỉ lệ lên 25% -> 50%."""
    r = StickyRouter(salt="test")
    r.set_percent(5)
    # Session có bucket = 15 (nằm ngoài 5% ban đầu, nhưng trong 25%)
    s_stable = _find_session_with_bucket(r, 10, 20, prefix="stable")
    # Session có bucket = 2 (nằm trong 5% ban đầu)
    s_canary = _find_session_with_bucket(r, 0, 5, prefix="canary")

    assert r.assign(s_stable) == "stable"
    assert r.assign(s_canary) == "canary"

    # Tăng tỉ lệ canary lên 25% rồi 50%: hai session đang mở KHÔNG đổi cohort
    r.set_percent(25)
    assert r.assign(s_stable) == "stable"
    assert r.assign(s_canary) == "canary"

    r.set_percent(50)
    assert r.assign(s_stable) == "stable"
    assert r.assign(s_canary) == "canary"

    # Session mới có bucket trong [10, 20) lúc này mới vào canary
    s_new = _find_session_with_bucket(r, 10, 20, prefix="new")
    assert r.assign(s_new) == "canary"


def test_abort_keeps_existing_canary_and_routes_new_to_stable():
    """Sau khi abort, session cũ vẫn giữ cohort để drain, session mới đi stable, và trả về danh sách canary đã sort."""
    r = StickyRouter(salt="test")
    r.set_percent(50)
    s_can_b = _find_session_with_bucket(r, 0, 50, prefix="ticket-b")
    s_can_a = _find_session_with_bucket(r, 0, 50, prefix="ticket-a")
    s_stb = _find_session_with_bucket(r, 50, 100, prefix="ticket-s")

    assert r.assign(s_can_b) == "canary"
    assert r.assign(s_can_a) == "canary"
    assert r.assign(s_stb) == "stable"

    to_drain = r.abort()
    assert r.aborted is True
    assert r.canary_percent == 0
    assert to_drain == sorted([s_can_a, s_can_b])

    # Session đang mở vẫn giữ cohort cũ (kể cả sau abort)
    assert r.assign(s_can_a) == "canary"
    assert r.assign(s_can_b) == "canary"

    # Session mới đi stable dù có bucket < 50
    s_new = _find_session_with_bucket(r, 0, 10, prefix="after-abort")
    assert r.assign(s_new) == "stable"


def test_end_session_releases_assignment():
    """Đóng session giải phóng assignment để session_id đó nếu mở lại sẽ nhận tỉ lệ hiện hành."""
    r = StickyRouter(salt="test")
    r.set_percent(5)
    sid = _find_session_with_bucket(r, 10, 20, prefix="reopen")
    assert r.assign(sid) == "stable"

    r.set_percent(30)
    assert r.assign(sid) == "stable"  # vẫn sticky khi chưa đóng

    r.end_session(sid)
    assert r.assign(sid) == "canary"  # mở lại sau khi đóng -> theo tỉ lệ mới 30%

