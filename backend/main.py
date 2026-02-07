# -*- coding: utf-8 -*-
"""
3xrich API: 주식 학습 + 종목 분석·스크리닝.
"""

from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse

from learning_data import LEARNING_TOPICS
from stock_service import (
    get_stock_info,
    screen_stocks,
    get_popular_tickers,
    get_100_tickers,
    top_returns_by_1m,
    get_usd_krw_daily_rate,
    MARKETS_SUPPORTED,
)

try:
    from naver_finance import get_naver_daily, get_naver_latest_price
except ImportError:
    get_naver_daily = None
    get_naver_latest_price = None

try:
    from data_collector import collect_all, get_snapshots_count, backfill_1y
    from ai_model import train as ai_train, ai_score_from_info, predict_from_info, is_model_loaded
except ImportError:
    collect_all = None
    get_snapshots_count = None
    backfill_1y = None
    ai_train = None
    ai_score_from_info = None
    predict_from_info = None
    is_model_loaded = lambda: False

app = FastAPI(
    title="3xrich",
    description="주식 투자 학습 & 가치 상승 가능 종목 분석 (한국·미국 주식만 지원)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "app": "3xrich",
        "message": "학습과 스크리닝 API",
        "markets": list(MARKETS_SUPPORTED),
        "note": "한국 주식(.KS/.KQ), 미국 주식(티커)만 사용합니다.",
    }


@app.get("/learning", response_model=list[dict[str, Any]])
def learning_topics() -> list[dict[str, Any]]:
    """학습 주제(지표 설명) 목록."""
    return LEARNING_TOPICS


@app.get("/learning/{topic_id}", response_model=dict[str, Any] | None)
def learning_topic(topic_id: str) -> dict[str, Any] | None:
    """특정 학습 주제 하나."""
    for t in LEARNING_TOPICS:
        if t.get("id") == topic_id:
            return t
    return None


@app.get("/stock/{ticker}", response_model=dict[str, Any])
def stock_detail(ticker: str) -> dict[str, Any]:
    """한 종목 상세 정보 (PER, ROE, EPS 등)."""
    return get_stock_info(ticker)


@app.get("/screen", response_model=list[dict[str, Any]])
def screen(
    symbols: Optional[str] = Query(None, description="쉼표 구분 심볼. 비면 인기 종목으로 스크린"),
    min_pe: Optional[float] = Query(None, description="PER 최소"),
    max_pe: Optional[float] = Query(None, description="PER 최대"),
    min_roe: Optional[float] = Query(None, description="ROE 최소 (%)"),
    min_market_cap: Optional[float] = Query(None, description="시가총액 최소"),
    include_ai: bool = Query(True, description="AI 학습 모델이 있으면 ai_score 포함"),
) -> list[dict[str, Any]]:
    """종목 스크리닝: 조건에 맞는 종목을 점수 순으로 반환. include_ai=True면 AI 점수 추가."""
    if symbols:
        ticker_list = [s.strip() for s in symbols.split(",") if s.strip()]
    else:
        ticker_list = get_popular_tickers()
    results = screen_stocks(
        ticker_list,
        min_pe=min_pe,
        max_pe=max_pe,
        min_roe=min_roe,
        min_market_cap=min_market_cap,
    )
    if include_ai and is_model_loaded() and ai_score_from_info:
        for r in results:
            s = ai_score_from_info(r)
            r["ai_score"] = s
    return results


@app.get("/tickers", response_model=list[str])
def tickers() -> list[str]:
    """스크리너 기본 후보 심볼 목록 (한국·미국)."""
    return get_popular_tickers()


@app.get("/top-returns", response_model=list[dict[str, Any]])
def top_returns(
    limit: int = Query(30, ge=1, le=100, description="상위 N개"),
) -> list[dict[str, Any]]:
    """100개 종목(임의 선정) 중 최근 1개월 수익률 상위 종목 반환."""
    ticker_list = get_100_tickers()
    return top_returns_by_1m(ticker_list, limit=limit)


@app.get("/markets", response_model=list[str])
def markets() -> list[str]:
    """지원 시장: KR(한국), US(미국)만."""
    return list(MARKETS_SUPPORTED)


@app.get("/exchange-rate", response_model=dict[str, Any] | None)
def exchange_rate() -> dict[str, Any] | None:
    """당일(또는 최근 거래일) USD/KRW 일평균 환율. 미국 주식 원화 표시용."""
    return get_usd_krw_daily_rate()


@app.post("/collect", response_model=dict[str, Any])
def collect_daily(
    symbols: Optional[str] = Query(None, description="쉼표 구분. 비면 기본 종목"),
) -> dict[str, Any]:
    """오늘(또는 최근) 기준 스냅샷 수집. AI 학습용 데이터 축적. 하루에 한 번 정도 호출 권장."""
    if collect_all is None:
        return {"error": "data_collector not available"}
    ticker_list = [s.strip() for s in symbols.split(",") if s.strip()] if symbols else None
    return collect_all(ticker_list)


@app.post("/collect/backfill", response_model=dict[str, Any])
def collect_backfill_1y(
    symbols: Optional[str] = Query(None, description="쉼표 구분. 비면 기본 종목"),
) -> dict[str, Any]:
    """1년치 과거 일봉을 한 번에 수집. 학습 기간을 1년으로 쓸 때 사용. PER·ROE 등은 현재 시점 값으로 적용."""
    if backfill_1y is None:
        return {"error": "data_collector not available"}
    ticker_list = [s.strip() for s in symbols.split(",") if s.strip()] if symbols else None
    return backfill_1y(ticker_list)


@app.post("/ai/train", response_model=dict[str, Any])
def train_ai() -> dict[str, Any]:
    """수집된 스냅샷으로 AI 모델 학습. 충분한 데이터가 있어야 함(수일치 수집 후)."""
    if ai_train is None:
        return {"ok": False, "error": "ai_model not available"}
    return ai_train()


@app.get("/ai/status", response_model=dict[str, Any])
def ai_status() -> dict[str, Any]:
    """AI 모델 로드 여부 및 수집된 스냅샷 수."""
    count = get_snapshots_count() if get_snapshots_count else 0
    return {"model_loaded": is_model_loaded(), "snapshots_count": count}


@app.get("/ai/score", response_model=dict[str, Any])
def ai_score(
    symbol: str = Query(..., description="종목 심볼"),
) -> dict[str, Any]:
    """한 종목에 대한 AI 예상 수익률·점수 (모델이 있을 때만)."""
    info = get_stock_info(symbol)
    if info.get("error"):
        return {"error": info.get("error"), "symbol": symbol}
    score = ai_score_from_info(info) if is_model_loaded() and ai_score_from_info else None
    expected_return = predict_from_info(info) if is_model_loaded() and predict_from_info else None
    return {
        "symbol": info.get("symbol", symbol),
        "ai_score": score,
        "ai_expected_return_5d": round(expected_return, 4) if expected_return is not None else None,
    }


@app.get("/naver-daily", response_model=list[dict[str, Any]] | dict[str, str] | None)
def naver_daily(
    symbol: str = Query(..., description="종목코드 6자리 (예: 005930)"),
    start_time: Optional[str] = Query(None, description="시작일 YYYYMMDD"),
    end_time: Optional[str] = Query(None, description="종료일 YYYYMMDD"),
) -> list[dict[str, Any]] | dict[str, str] | None:
    """네이버 금융 비공식 URL로 한국 주식 일별 시세. 개인·학습용 소량 사용만 권장."""
    if get_naver_daily is None:
        return {"error": "naver_finance module not available"}
    result = get_naver_daily(symbol.strip(), start_date=start_time, end_date=end_time)
    return result


# 프로젝트 루트의 standalone.html 서빙 (백엔드만 실행해도 화면 확인 가능)
_standalone_path = Path(__file__).resolve().parent.parent / "standalone.html"


@app.get("/app", response_class=HTMLResponse)
def serve_app() -> HTMLResponse:
    """단일 HTML 앱 제공. 브라우저에서 http://127.0.0.1:8000/app 로 접속."""
    if _standalone_path.exists():
        return FileResponse(_standalone_path, media_type="text/html; charset=utf-8")
    return HTMLResponse("<p>standalone.html을 프로젝트 루트에 두세요.</p>", status_code=404)
