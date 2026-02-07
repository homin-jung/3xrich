# -*- coding: utf-8 -*-
"""
하루 전(또는 최근 거래일) 기준으로 종목 스냅샷 수집·저장.
AI 학습용 과거 데이터 축적용. 실시간이 아니어도 됨.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from stock_service import get_stock_info, get_popular_tickers, get_ticker

# 저장 경로: backend/data/daily_snapshots.json
DATA_DIR = Path(__file__).resolve().parent / "data"
SNAPSHOTS_FILE = DATA_DIR / "daily_snapshots.json"


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_snapshots() -> list[dict[str, Any]]:
    _ensure_data_dir()
    if not SNAPSHOTS_FILE.exists():
        return []
    try:
        with open(SNAPSHOTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save_snapshots(data: list[dict[str, Any]]) -> None:
    _ensure_data_dir()
    with open(SNAPSHOTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=0)


def collect_one(symbol: str) -> Optional[dict[str, Any]]:
    """
    한 종목의 현재(또는 최근) 스냅샷 생성.
    반환: { date, symbol, market, close, pe, roe, revenueGrowth, profitMargins, marketCap } 또는 None
    """
    info = get_stock_info(symbol)
    if info.get("error"):
        return None
    close = info.get("currentPrice")
    if close is None:
        return None
    # 기준일: 오늘(실제로는 API가 주는 최신 데이터 기준)
    date_str = datetime.now().strftime("%Y-%m-%d")
    row = {
        "date": date_str,
        "symbol": info.get("symbol", symbol),
        "market": info.get("market", ""),
        "close": float(close),
        "pe": info.get("pe"),
        "roe": info.get("roe"),
        "revenueGrowth": info.get("revenueGrowth"),
        "profitMargins": info.get("profitMargins"),
        "marketCap": info.get("marketCap"),
    }
    return row


def collect_all(symbols: Optional[list[str]] = None) -> dict[str, Any]:
    """
    지정 종목(또는 기본 종목)에 대해 스냅샷 수집 후 파일에 append.
    반환: { collected: N, total_rows: M, error?: str }
    """
    tickers = symbols or get_popular_tickers()
    existing = _load_snapshots()
    date_str = datetime.now().strftime("%Y-%m-%d")
    collected = 0
    for sym in tickers:
        row = collect_one(sym)
        if row:
            existing.append(row)
            collected += 1
    try:
        _save_snapshots(existing)
        return {"collected": collected, "total_rows": len(existing)}
    except Exception as e:
        return {"collected": collected, "total_rows": len(existing), "error": str(e)}


def get_snapshots_count() -> int:
    """저장된 스냅샷 행 수."""
    return len(_load_snapshots())


def backfill_1y(symbols: Optional[list[str]] = None) -> dict[str, Any]:
    """
    1년치 과거 일봉을 한 번에 수집해 스냅샷으로 저장.
    - yfinance history(period="1y")로 일별 종가 수집.
    - PER·ROE 등 재무 지표는 현재 시점 값으로 동일 적용(과거 시점 지표는 API 한계로 미제공).
    반환: { backfilled: N, total_rows: M, error?: str }
    """
    tickers = symbols or get_popular_tickers()
    existing = _load_snapshots()
    backfilled = 0
    for sym in tickers:
        t = get_ticker(sym)
        if not t:
            continue
        try:
            hist = t.history(period="1y")
        except Exception:
            continue
        if hist is None or hist.empty:
            continue
        # 현재 시점 재무 지표(한 번만 조회)
        info = get_stock_info(sym)
        if info.get("error"):
            pe = roe = rev = margin = cap = None
            market = ""
        else:
            pe = info.get("pe")
            roe = info.get("roe")
            rev = info.get("revenueGrowth")
            margin = info.get("profitMargins")
            if margin is not None:
                margin = margin * 100 if margin <= 1 else margin
            cap = info.get("marketCap")
            market = info.get("market", "")
        symbol_out = info.get("symbol", sym) if not info.get("error") else sym
        for idx in hist.index:
            close = hist.loc[idx].get("Close")
            if close is None or (hasattr(close, "__float__") and close != close):
                continue
            date_str = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)[:10]
            row = {
                "date": date_str,
                "symbol": symbol_out,
                "market": market,
                "close": float(close),
                "pe": pe,
                "roe": roe,
                "revenueGrowth": rev,
                "profitMargins": margin,
                "marketCap": cap,
            }
            existing.append(row)
            backfilled += 1
    try:
        _save_snapshots(existing)
        return {"backfilled": backfilled, "total_rows": len(existing)}
    except Exception as e:
        return {"backfilled": backfilled, "total_rows": len(existing), "error": str(e)}
