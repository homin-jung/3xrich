# 3xrich 실행 방법

## 준비

- **Python 3** 가 필요합니다.  
  - [python.org/downloads](https://www.python.org/downloads/) 에서 설치 시 **"Add Python to PATH"** 를 반드시 체크하세요.

## 한 번에 화면 보기 (권장)

1. 터미널(PowerShell)에서 프로젝트 폴더로 이동:
   ```powershell
   cd c:\workspacce\3xrich
   ```
2. 백엔드 실행:
   ```powershell
   .\run-backend.ps1
   ```
3. 브라우저에서 아래 주소로 접속:
   - **앱 화면**: http://127.0.0.1:8000/app  
   - **API 문서**: http://127.0.0.1:8000/docs  

백엔드가 떠 있는 동안 위 주소로 접속하면 **홈 / 학습 / 종목 분석** 화면을 사용할 수 있습니다.

## 수동 실행 (백엔드만)

```powershell
cd c:\workspacce\3xrich\backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

이후 브라우저에서 **http://127.0.0.1:8000/app** 로 접속하세요.

## 프론트엔드만 (React, 선택)

Node.js가 설치되어 있다면:

```powershell
cd c:\workspacce\3xrich\frontend
npm install
npm run dev
```

브라우저: http://localhost:5173  
(백엔드는 별도로 `run-backend.ps1` 또는 위 수동 방법으로 실행해야 합니다.)
