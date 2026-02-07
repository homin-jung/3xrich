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
    MARKETS_SUPPORTED,
)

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
) -> list[dict[str, Any]]:
    """종목 스크리닝: 조건에 맞는 종목을 점수 순으로 반환."""
    if symbols:
        ticker_list = [s.strip() for s in symbols.split(",") if s.strip()]
    else:
        ticker_list = get_popular_tickers()
    return screen_stocks(
        ticker_list,
        min_pe=min_pe,
        max_pe=max_pe,
        min_roe=min_roe,
        min_market_cap=min_market_cap,
    )


@app.get("/tickers", response_model=list[str])
def tickers() -> list[str]:
    """스크리너 기본 후보 심볼 목록 (한국·미국)."""
    return get_popular_tickers()


@app.get("/markets", response_model=list[str])
def markets() -> list[str]:
    """지원 시장: KR(한국), US(미국)만."""
    return list(MARKETS_SUPPORTED)


# 프로젝트 루트의 standalone.html 서빙 (백엔드만 실행해도 화면 확인 가능)
_standalone_path = Path(__file__).resolve().parent.parent / "standalone.html"


@app.get("/app", response_class=HTMLResponse)
def serve_app() -> HTMLResponse:
    """단일 HTML 앱 제공. 브라우저에서 http://127.0.0.1:8000/app 로 접속."""
    if _standalone_path.exists():
        return FileResponse(_standalone_path, media_type="text/html; charset=utf-8")
    return HTMLResponse("<p>standalone.html을 프로젝트 루트에 두세요.</p>", status_code=404)
