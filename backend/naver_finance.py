# -*- coding: utf-8 -*-
"""
네이버 금융 비공식 URL로 한국 주식 일별 시세 조회 (선택 사항).

- 공식 API가 아니며, 사양 변경·중단 시 예고 없이 동작이 바뀔 수 있습니다.
- 개인·학습·소량 사용만 권장하며, 과도한 요청 시 IP 제한이 있을 수 있습니다.
- 참고: https://api.finance.naver.com/siseJson.naver (비공식)
"""

from __future__ import annotations

import ast
from datetime import datetime, timedelta
from typing import Any, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

NAVER_SISE_URL = "https://api.finance.naver.com/siseJson.naver"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def get_naver_daily(
    symbol: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    timeframe: str = "day",
) -> Optional[list[dict[str, Any]]]:
    """
    네이버 금융 비공식 URL로 일별 시세 조회.

    - symbol: 종목코드 6자리 (예: 005930, 035420)
    - start_date, end_date: YYYYMMDD. None이면 최근 1주일 구간 사용
    - timeframe: 'day' | 'week' | 'month'
    - 반환: [{"날짜": "2024.01.15", "종가": 72000, ...}, ...]  실패 시 None
    """
    code = (symbol or "").strip()
    if len(code) != 6 or not code.isdigit():
        return None
    if end_date is None:
        end_d = datetime.now()
        end_date = end_d.strftime("%Y%m%d")
    if start_date is None:
        start_d = datetime.now() - timedelta(days=7)
        start_date = start_d.strftime("%Y%m%d")
    params = {
        "symbol": code,
        "requestType": 1,
        "startTime": start_date,
        "endTime": end_date,
        "timeframe": timeframe,
    }
    try:
        req = Request(
            f"{NAVER_SISE_URL}?{urlencode(params)}",
            headers={"User-Agent": USER_AGENT},
        )
        with urlopen(req, timeout=10) as resp:
            text = (resp.read().decode("utf-8", errors="replace") or "").strip()
        if not text:
            return None
        raw = ast.literal_eval(text)
        if not isinstance(raw, list) or len(raw) < 2:
            return None
        # 보통 첫 행이 헤더, 이후가 데이터
        header = raw[0]
        rows = raw[1:]
        result = []
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) < len(header):
                continue
            item = {}
            for i, key in enumerate(header):
                if i < len(row):
                    val = row[i]
                    if isinstance(val, str) and val.replace(".", "").replace("-", "").isdigit():
                        try:
                            if "." in val:
                                val = float(val)
                            else:
                                val = int(val)
                        except ValueError:
                            pass
                    item[str(key)] = val
            if item:
                result.append(item)
        return result if result else None
    except Exception:
        return None


def get_naver_latest_price(symbol: str) -> Optional[float]:
    """
    해당 종목의 최근 거래일 종가 (원화). 네이버 비공식 URL 사용.
    실패 시 None.
    """
    rows = get_naver_daily(symbol)
    if not rows:
        return None
    # 첫 행이 가장 최근일 가능 (응답 순서에 따라 다를 수 있음)
    for r in rows:
        close = r.get("종가") or r.get("close")
        if close is not None:
            try:
                return float(close)
            except (TypeError, ValueError):
                continue
    return None
