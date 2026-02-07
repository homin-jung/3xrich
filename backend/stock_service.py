# -*- coding: utf-8 -*-
"""주식 데이터 조회 및 단순 점수(스크리닝) 로직. 한국·미국 주식만 지원."""

from typing import Any, Optional

import yfinance as yf

# 지원 시장: 한국(KR), 미국(US)만 사용
MARKETS_SUPPORTED = ("KR", "US")

# 한국: Yahoo Finance 형식 — KOSPI는 .KS, KOSDAQ은 .KQ
# 예: 005930.KS (삼성전자), 051910.KQ (LG화학)

# USD/KRW: Yahoo Finance KRW=X (1 USD = N KRW)


def get_usd_krw_daily_rate() -> dict[str, Any] | None:
    """
    당일(또는 최근 거래일) USD/KRW 하루 평균 환율.
    해당일 (High+Low)/2 를 일평균으로 사용.
    """
    try:
        ticker = yf.Ticker("KRW=X")
        # 최근 5일 이내 데이터 (주말/휴일 제외)
        hist = ticker.history(period="5d")
        if hist is None or hist.empty:
            return None
        # 가장 최근 거래일
        last = hist.iloc[-1]
        high = last.get("High")
        low = last.get("Low")
        if high is not None and low is not None:
            rate = (float(high) + float(low)) / 2
        else:
            close = last.get("Close")
            if close is not None:
                rate = float(close)
            else:
                return None
        date_str = hist.index[-1].strftime("%Y-%m-%d") if hasattr(hist.index[-1], "strftime") else str(hist.index[-1])[:10]
        return {"usdKrw": round(rate, 2), "date": date_str}
    except Exception:
        return None


def _normalize_ticker(symbol: str) -> str:
    """
    입력 심볼을 Yahoo Finance 형식으로 정규화.
    - 미국: 그대로 (예: AAPL, BRK-B)
    - 한국 6자리 숫자: .KS 부여 (KOSPI). 이미 .KS/.KQ 있으면 유지.
    """
    s = (symbol or "").strip().upper()
    if not s:
        return s
    # 이미 거래소 접미사가 있으면 그대로
    if ".KS" in s or ".KQ" in s:
        return s
    # 한국 6자리 숫자 → KOSPI(.KS)로 조회
    if len(s) == 6 and s.isdigit():
        return f"{s}.KS"
    return s


def get_ticker(ticker_symbol: str) -> Optional[yf.Ticker]:
    """심볼로 yfinance Ticker 객체 반환 (한국·미국 형식 정규화)."""
    s = _normalize_ticker(ticker_symbol)
    if not s:
        return None
    return yf.Ticker(s)


def get_stock_info(ticker_symbol: str) -> dict[str, Any]:
    """
    한 종목의 기본 정보 + 주요 지표 반환.
    학습·분석용으로 PER, ROE, EPS, 시가총액, 매출 성장 등 포함.
    """
    t = get_ticker(ticker_symbol)
    if not t:
        return {"error": "invalid ticker", "symbol": ticker_symbol}

    try:
        info = t.info
    except Exception as e:
        return {"error": str(e), "symbol": ticker_symbol}

    if not info or "symbol" not in info:
        return {"error": "no data", "symbol": ticker_symbol}

    # 필요한 지표만 정리 (키 없으면 None)
    def _num(key: str) -> Optional[float]:
        v = info.get(key)
        if v is None:
            return None
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    def _str(key: str) -> Optional[str]:
        v = info.get(key)
        return str(v).strip() if v is not None else None

    # 시가총액: marketCap 또는 price * shares
    market_cap = _num("marketCap")
    if market_cap is None and _num("regularMarketPrice") and _num("sharesOutstanding"):
        market_cap = _num("regularMarketPrice") * _num("sharesOutstanding")

    # 부채비율: totalDebt / totalStockholderEquity * 100
    equity = _num("totalStockholderEquity")
    total_debt = _num("totalDebt")
    debt_ratio = None
    if equity and equity > 0 and total_debt is not None:
        debt_ratio = (total_debt / equity) * 100

    # 매출 성장: revenueGrowth (이미 비율)
    revenue_growth = _num("revenueGrowth")
    if revenue_growth is not None:
        revenue_growth = revenue_growth * 100  # % 표시

    normalized = _normalize_ticker(ticker_symbol)
    return {
        "symbol": _str("symbol") or normalized,
        "shortName": _str("shortName"),
        "longName": _str("longName"),
        "sector": _str("sector"),
        "industry": _str("industry"),
        "currentPrice": _num("regularMarketPrice") or _num("currentPrice"),
        "marketCap": market_cap,
        "pe": _num("trailingPE") or _num("forwardPE"),
        "eps": _num("trailingEps") or _num("forwardEps"),
        "roe": _num("returnOnEquity") and _num("returnOnEquity") * 100 or None,
        "revenueGrowth": revenue_growth,
        "debtToEquity": debt_ratio,
        "profitMargins": _num("profitMargins") and _num("profitMargins") * 100 or None,
        "recommendation": _str("recommendationKey"),
        "market": "KR" if (".KS" in normalized or ".KQ" in normalized) else "US",
    }


def _score_one(info: dict[str, Any]) -> float:
    """
    한 종목에 0~100 점수 부여 (높을수록 가치·성장 관점에서 유리하다고 가정).
    지표가 없으면 해당 항목은 0점 처리.
    """
    score = 0.0
    weight_pe = 25
    weight_roe = 25
    weight_growth = 25
    weight_margin = 25

    # PER: 낮을수록 좋다. 0~30 구간을 100점으로 매핑 (30 이상이면 0점)
    pe = info.get("pe")
    if pe is not None and pe > 0:
        if pe <= 30:
            score += weight_pe * (1 - pe / 30)
        # pe > 30 이면 0점

    # ROE: 높을수록 좋다. 0~30% 구간을 100점으로
    roe = info.get("roe")
    if roe is not None and roe >= 0:
        score += weight_roe * min(1.0, roe / 30)

    # 매출 성장: 높을수록 좋다. 0~50% 구간을 100점으로
    growth = info.get("revenueGrowth")
    if growth is not None and growth >= 0:
        score += weight_growth * min(1.0, growth / 50)

    # 이익률: profitMargins 양수면 가산
    margin = info.get("profitMargins")
    if margin is not None and margin > 0:
        score += weight_margin * min(1.0, margin / 20)  # 20% 이상이면 만점

    return round(score, 1)


def screen_stocks(
    symbols: list[str],
    min_pe: Optional[float] = None,
    max_pe: Optional[float] = None,
    min_roe: Optional[float] = None,
    min_market_cap: Optional[float] = None,
) -> list[dict[str, Any]]:
    """
    주어진 심볼 리스트에 대해 정보를 가져온 뒤,
    선택적 필터(min_pe, max_pe, min_roe, min_market_cap) 적용 후
    점수로 정렬해 반환.
    """
    results = []
    for sym in symbols:
        if not (sym and str(sym).strip()):
            continue
        info = get_stock_info(str(sym).strip())
        if info.get("error"):
            continue

        # 필터
        if min_pe is not None:
            pe = info.get("pe")
            if pe is None or pe < min_pe:
                continue
        if max_pe is not None:
            pe = info.get("pe")
            if pe is None or pe > max_pe:
                continue
        if min_roe is not None:
            roe = info.get("roe")
            if roe is None or roe < min_roe:
                continue
        if min_market_cap is not None:
            cap = info.get("marketCap")
            if cap is None or cap < min_market_cap:
                continue

        info["score"] = _score_one(info)
        results.append(info)

    results.sort(key=lambda x: (x.get("score") or 0), reverse=True)
    return results


def get_popular_tickers() -> list[str]:
    """스크리너 기본 후보: 한국·미국 대표 종목만 (한국 .KS/.KQ, 미국 티커)."""
    korean = [
        "005930.KS", "000660.KS", "035420.KS", "035720.KS", "006400.KS",
        "051910.KQ", "207940.KS", "373220.KS", "005380.KS", "000270.KS",
    ]
    us = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
        "JPM", "V", "JNJ", "WMT", "HD", "DIS", "NFLX", "AMD", "COST",
    ]
    return korean + us


def get_100_tickers() -> list[str]:
    """수익률 상위 표현용 100개 종목 (한국·미국 혼합, 임의 선정)."""
    korean = [
        "005930.KS", "000660.KS", "035420.KS", "035720.KS", "006400.KS",
        "051910.KQ", "207940.KS", "373220.KS", "005380.KS", "000270.KS",
        "068270.KS", "012330.KS", "003670.KS", "051900.KS", "066570.KS",
        "000810.KS", "034730.KS", "017670.KS", "009150.KS", "024110.KS",
        "028260.KS", "032830.KS", "018880.KS", "011200.KS", "009540.KS",
    ]
    us = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "BRK-B",
        "JPM", "V", "JNJ", "WMT", "PG", "MA", "HD", "DIS", "NFLX", "ADBE",
        "PYPL", "CRM", "INTC", "AMD", "PEP", "KO", "NKE", "COST", "TMO",
        "ABT", "DHR", "NEE", "PM", "TXN", "UNP", "HON", "RTX", "UPS",
        "LOW", "BMY", "AMGN", "QCOM", "INTU", "SBUX", "LMT", "AXP",
        "DE", "GILD", "MDT", "CVX", "BKNG", "ADI", "REGN", "C",
        "CAT", "AMAT", "TJX", "VRTX", "MMC", "SCHW", "CB", "CL",
        "SO", "DUK", "BDX", "BSX", "EOG", "SLB", "MO", "APD",
        "ZTS", "PGR", "AON", "CME", "WM", "APTV", "KLAC", "SNPS",
        "CDNS", "SHW", "ECL", "ITW", "FIS", "ICE", "EQIX", "MU",
        "MNST", "ORLY", "LRCX", "NXPI", "MAR", "PSA", "AEP", "PCAR",
    ]
    out = list(dict.fromkeys(korean + us))  # 순서 유지하며 중복 제거
    return out[:100]


def get_return_1m(ticker_symbol: str) -> Optional[float]:
    """
    해당 종목의 최근 1개월 수익률 (과거 1개월 전 종가 대비 현재 종가).
    반환: 수익률 (예: 0.05 = 5%). 실패 시 None.
    """
    t = get_ticker(ticker_symbol)
    if not t:
        return None
    try:
        hist = t.history(period="1mo")
        if hist is None or len(hist) < 2:
            return None
        close_now = hist["Close"].iloc[-1]
        close_1m = hist["Close"].iloc[0]
        if close_1m is None or close_1m == 0:
            return None
        return (float(close_now) - float(close_1m)) / float(close_1m)
    except Exception:
        return None


def top_returns_by_1m(tickers: list[str], limit: int = 30) -> list[dict[str, Any]]:
    """
    100개 등 지정 종목에 대해 1개월 수익률 계산 후 상위 limit개 반환.
    각 항목: symbol, shortName, market, return_1m, currentPrice, marketCap 등.
    """
    results = []
    for sym in tickers:
        if not (sym and str(sym).strip()):
            continue
        info = get_stock_info(str(sym).strip())
        if info.get("error"):
            continue
        ret = get_return_1m(sym)
        if ret is None:
            continue
        info["return_1m"] = round(ret * 100, 2)  # % 로 저장
        results.append(info)
    results.sort(key=lambda x: x.get("return_1m", -999), reverse=True)
    return results[:limit]
