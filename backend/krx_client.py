# -*- coding: utf-8 -*-
"""
한국거래소(KRX) OPEN API 연동 (선택 사항).

- 사용 조건: KRX OPEN API 회원가입 → API 인증키 신청 → "유가증권 일별매매정보" 등 서비스 이용 신청 승인
- 인증키를 환경 변수 KRX_API_KEY 에 넣으면, 한국 주식 조회 시 KRX 데이터를 우선 사용할 수 있도록 확장 가능합니다.
- 실제 API URL·파라미터는 KRX OPEN API 개발 명세서(서비스 승인 후 제공)에서 확인해야 합니다.
- 참고: https://openapi.krx.co.kr/contents/OPP/INFO/OPPINFO001.jsp
"""

from __future__ import annotations

import os
from typing import Any, Optional

# 서비스 승인 후 KRX 개발 명세서에서 확인한 실제 URL로 교체
# (예: 유가증권 일별매매정보 등)
KRX_API_BASE = os.environ.get("KRX_API_BASE", "https://openapi.krx.co.kr")


def get_auth_key() -> Optional[str]:
    """환경 변수에 설정된 KRX API 인증키 반환."""
    return os.environ.get("KRX_API_KEY") or None


def get_krx_daily_trade(
    isu_cd: str,
    bas_dd: str,
) -> Optional[dict[str, Any]]:
    """
    KRX 일별매매정보 조회 (실제 URL·스펙은 KRX 개발 명세서 참고).

    - isu_cd: 종목코드 (6자리, 예: 005930)
    - bas_dd: 기준일자 (YYYYMMDD)
    - 반환: KRX 명세에 따른 일별 시세/거래량 등. 미구현 시 None.
    """
    auth = get_auth_key()
    if not auth:
        return None
    # TODO: KRX 개발 명세서 확인 후 실제 엔드포인트·파라미터로 요청 구현
    # 예시 (실제 경로·파라미터는 명세서 기준):
    # requests.get(
    #     f"{KRX_API_BASE}/...",
    #     headers={"AUTH_KEY": auth},
    #     params={"basDd": bas_dd, "isuCd": isu_cd},
    # )
    return None
