# -*- coding: utf-8 -*-
"""
AI 주식 학습: 수집된 일별 스냅샷으로 미래 수익률(또는 상승 여부) 예측 모델.
실시간이 아니며, 하루 전 데이터를 모아 학습해도 됨.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Optional

import numpy as np

# sklearn은 requirements에 추가
try:
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import StandardScaler
    import joblib
except ImportError:
    RandomForestRegressor = None
    SimpleImputer = None
    StandardScaler = None
    joblib = None

from data_collector import _load_snapshots

MODEL_DIR = Path(__file__).resolve().parent / "data"
MODEL_FILE = MODEL_DIR / "ai_model.joblib"
SCALER_FILE = MODEL_DIR / "ai_scaler.joblib"
IMPUTER_FILE = MODEL_DIR / "ai_imputer.joblib"

FEATURE_KEYS = ["pe", "roe", "revenueGrowth", "profitMargins", "log_market_cap"]
FORWARD_DAYS = 5  # 5일 후 수익률을 예측 타깃으로 사용


def _safe_log(x: Optional[float]) -> Optional[float]:
    if x is None or (isinstance(x, (int, float)) and (x <= 0 or math.isnan(x))):
        return None
    try:
        return math.log1p(float(x))
    except (TypeError, ValueError):
        return None


def _build_dataset(snapshots: list[dict[str, Any]]) -> tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    """
    스냅샷에서 (features, target) 구성.
    target = FORWARD_DAYS 일 후 수익률 = (close_future - close) / close
    """
    if not snapshots:
        return None, None
    # symbol별로 정렬 후 연속된 날짜에서 forward return 계산
    from collections import defaultdict
    by_symbol: dict[str, list[dict]] = defaultdict(list)
    for row in snapshots:
        by_symbol[row["symbol"]].append(row)
    X_list, y_list = [], []
    for symbol, rows in by_symbol.items():
        # 같은 날짜 중복 제거(마지막 것만 사용)
        by_date = {r["date"]: r for r in rows}
        rows_sorted = sorted(by_date.values(), key=lambda r: r["date"])
        for i in range(len(rows_sorted) - FORWARD_DAYS):
            r_now = rows_sorted[i]
            r_future = rows_sorted[i + FORWARD_DAYS]
            close_now = r_now.get("close")
            close_future = r_future.get("close")
            if close_now is None or close_future is None or close_now <= 0:
                continue
            target = (float(close_future) - float(close_now)) / float(close_now)
            pe = r_now.get("pe")
            roe = r_now.get("roe")
            rev = r_now.get("revenueGrowth")
            margin = r_now.get("profitMargins")
            cap = r_now.get("marketCap")
            log_cap = _safe_log(cap) if cap is not None else None
            X_list.append([pe, roe, rev, margin, log_cap])
            y_list.append(target)
    if not X_list:
        return None, None
    return np.array(X_list, dtype=float), np.array(y_list, dtype=float)


def train() -> dict[str, Any]:
    """
    수집된 스냅샷으로 모델 학습. 저장 후 결과 반환.
    """
    if RandomForestRegressor is None or joblib is None:
        return {"ok": False, "error": "scikit-learn or joblib not installed"}
    snapshots = _load_snapshots()
    X, y = _build_dataset(snapshots)
    if X is None or y is None or len(X) < 10:
        return {
            "ok": False,
            "error": "Not enough training data. Collect more daily snapshots (need at least 10 samples with 5-day forward returns).",
            "snapshots_count": len(snapshots),
        }
    # 결측치 보간
    imputer = SimpleImputer(strategy="median")
    X_imp = imputer.fit_transform(X)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imp)
    model = RandomForestRegressor(n_estimators=50, max_depth=6, random_state=42, min_samples_leaf=5)
    model.fit(X_scaled, y)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    joblib.dump(scaler, SCALER_FILE)
    joblib.dump(imputer, IMPUTER_FILE)
    return {
        "ok": True,
        "samples": len(X),
        "snapshots_count": len(snapshots),
        "message": "Model trained. Use /ai/score to get AI predictions.",
    }


def _load_model() -> tuple[Any, Any, Any]:
    """(model, scaler, imputer) 또는 (None, None, None)"""
    if not MODEL_FILE.exists() or joblib is None:
        return None, None, None
    try:
        model = joblib.load(MODEL_FILE)
        scaler = joblib.load(SCALER_FILE) if SCALER_FILE.exists() else None
        imputer = joblib.load(IMPUTER_FILE) if IMPUTER_FILE.exists() else None
        return model, scaler, imputer
    except Exception:
        return None, None, None


def predict_from_info(info: dict[str, Any]) -> Optional[float]:
    """
    한 종목의 현재 정보(pe, roe, revenueGrowth, profitMargins, marketCap)로
    AI 예상 수익률(forward return) 반환. 모델 없으면 None.
    """
    model, scaler, imputer = _load_model()
    if model is None or scaler is None or imputer is None:
        return None
    pe = info.get("pe")
    roe = info.get("roe")
    rev = info.get("revenueGrowth")
    margin = info.get("profitMargins")
    cap = info.get("marketCap")
    log_cap = _safe_log(cap) if cap is not None else None
    row = np.array([[pe, roe, rev, margin, log_cap]], dtype=float)
    row = imputer.transform(row)
    row = scaler.transform(row)
    pred = model.predict(row)
    return float(pred[0]) if pred is not None and len(pred) else None


def ai_score_from_info(info: dict[str, Any]) -> Optional[float]:
    """
    예상 수익률을 0~100 점수로 변환 (구간 매핑).
    """
    pred = predict_from_info(info)
    if pred is None:
        return None
    # 수익률 -0.2 ~ 0.2 를 0~100으로 매핑
    t = max(-0.2, min(0.2, pred))
    score = (t + 0.2) / 0.4 * 100
    return round(score, 1)


def is_model_loaded() -> bool:
    return _load_model()[0] is not None
