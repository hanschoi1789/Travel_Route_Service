"""Part 2 최종 장소 선정에 쓰는 영업시간 계산.

opening_intervals는 Part 2 후보 한 행을 받아 여행 날짜의 영업 구간과
정보 출처를 돌려준다. visit_start_windows는 확인된 영업 구간과 일정 범위,
체류시간으로 방문을 시작할 수 있는 구간을 계산한다. 시간 단위는 분이다.
"""

import json
import math
from datetime import date, datetime, timedelta, timezone
from typing import Any

KST = timezone(timedelta(hours=9))


def _json_value(value: Any, default=None):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return default
    return json.loads(value) if isinstance(value, str) else value


def _merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if end <= start:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def _point_date(point):
    value = point.get("date")
    return date(value["year"], value["month"], value["day"]) if value else None


def _minute(point):
    return int(point.get("hour", 0)) * 60 + int(point.get("minute", 0))


def opening_intervals(row: dict) -> tuple[list | None, str]:
    """당일 영업구간(자정부터 분). None=미제공, []=휴무. 분할·심야 영업을 처리한다."""
    trip = date.fromisoformat(str(row["여행날짜"]))
    fetched = datetime.fromisoformat(str(row["조회시각"])).astimezone(KST).date()
    current = _json_value(row["현재영업시간JSON"])
    use_current = 0 <= (trip - fetched).days <= 6 and current is not None
    hours = current if use_current else _json_value(row["정규영업시간JSON"])
    source = "currentOpeningHours" if use_current else "regularOpeningHours"
    if not isinstance(hours, dict) or "periods" not in hours:
        # 생략된 필드만으로 '휴무' 또는 '24시간 영업'이라고 단정하지 않는다.
        return None, "unknown"
    periods = hours["periods"]
    if not isinstance(periods, list):
        return None, "unknown"
    windows = []
    for period in periods:
        opened, closed = period.get("open", {}), period.get("close")
        if not opened:
            return None, "unknown"
        if closed is None:
            if not use_current and opened.get("day") == 0 and _minute(opened) == 0:
                return [[0, 1440]], source
            # 정규 24시간 영업의 공식 표현은 현재 영업시간에도 쓰일 수 있다.
            if opened.get("day") == 0 and _minute(opened) == 0 and not opened.get("date"):
                return [[0, 1440]], source
            return None, "unknown"
        open_date, close_date = _point_date(opened), _point_date(closed)
        if use_current and open_date is not None and close_date is not None:
            start = (open_date - trip).days * 1440 + _minute(opened)
            end = (close_date - trip).days * 1440 + _minute(closed)
            if closed.get("truncated") and _minute(closed) == 1439:
                end += 1
            windows.append([max(start, 0), min(end, 1440)])
        else:
            weekday = (trip.weekday() + 1) % 7  # Google: 일요일=0
            start = int(opened.get("day", 0)) * 1440 + _minute(opened)
            end = int(closed.get("day", 0)) * 1440 + _minute(closed)
            if end <= start:
                end += 10080
            for shift in (-10080, 0, 10080):
                windows.append([max(0, start + shift - weekday * 1440),
                                min(1440, end + shift - weekday * 1440)])
    return _merge_intervals(windows), source


def visit_start_windows(intervals, start, end, stay):
    """영업 구간과 일정 안에서 체류를 마칠 수 있는 시작 시각의 범위."""
    return [[max(a, start), min(b, end) - stay]
            for a, b in intervals if max(a, start) + stay <= min(b, end)]
