# 3xrich

**세 배로 부자가 되고 싶다.** 수단은 주식 투자.

이 프로젝트는 다음 두 가지를 목표로 합니다.

1. **주식 투자 학습** – 가치 투자에 필요한 지표와 개념을 쉽게 배웁니다.
2. **종목 분석·스크리닝** – 재무 지표를 바탕으로 가치가 오를 가능성이 있는 종목을 찾아봅니다.

## ⚠️ 면책 조항

- 이 프로그램은 **교육·학습용**입니다.
- **투자 조언·추천이 아니며**, 결과에 따른 손익에 대한 책임은 전적으로 투자자 본인에게 있습니다.
- 실제 투자 전 반드시 본인 판단과 전문가 상담을 권합니다.

## 구조

- **backend** – Python FastAPI, 주가·재무 데이터 조회 및 스크리너/점수 로직
- **frontend** – 학습 콘텐츠 + 종목 검색/분석 UI

## 실행 방법

### 백엔드 (API)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### 프론트엔드

```bash
cd frontend
npm install
npm run dev
```

브라우저에서 프론트엔드 주소(예: http://localhost:5173)로 접속합니다.

## 지원 종목

- **한국 주식**: KOSPI(.KS), KOSDAQ(.KQ) — 예: `005930.KS`, `051910.KQ` (6자리만 입력 시 자동으로 `.KS` 적용)
- **미국 주식**: NYSE/NASDAQ 티커 — 예: `AAPL`, `MSFT`

위 두 시장만 사용하며, 데이터는 [Yahoo Finance](https://finance.yahoo.com/) 기반(비상업적/교육 목적)입니다.
