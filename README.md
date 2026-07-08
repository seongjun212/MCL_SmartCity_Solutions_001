# 횡성군 아이키움 생활 플랫폼 PoC

사용자 모바일 앱, 운영자 웹 대시보드, 내부 관리 CLI가 하나의 FastAPI·PostgreSQL 백엔드를 사용하는 1차 PoC monorepo입니다. 현재 목표는 각 영역의 책임과 실행 구조를 검증하는 것이며 완성형 서비스나 CMS를 구현하지 않습니다.

## 프로젝트 구조

```text
backend/
  alembic/                 # PostgreSQL schema migration
  app/
    api/                   # FastAPI endpoint
    cli/                   # 내부 운영용 Typer 명령
    core/                  # 설정, DB engine/session
    models/                # SQLModel DB 모델
    schemas/               # API 요청/응답 모델
    services/              # 나이 계산, 저장, seed/운영 로직
    seed/                   # 외부 API 대신 사용하는 샘플 JSON
    tests/                  # API 테스트
mobile/
  src/api/                 # 모바일용 백엔드 client
  src/auth/                # SecureStore token 저장
  src/screens/             # 로그인·회원가입·메인·상세 화면
docker-compose.yml         # 선택적으로 실행하는 PostgreSQL
.env.example               # 공통 환경 변수 예시
```

## 영역별 역할

- `mobile`: 보호자가 가입·로그인하고 자녀 기준 추천과 상세를 확인하는 React Native + Expo 앱입니다.
- `admin-web`: 당사 내부 운영자용 대시보드 영역입니다. 현재 작업 트리에는 앱 소스와 `package.json`이 없어 실행 대상에 포함되지 않습니다.
- `backend/app/cli`: 개발자와 내부 운영자가 DB 상태, seed 적재, 서비스 검수·상태 변경, 자녀별 매칭 후보를 터미널에서 관리하는 도구입니다.
- `backend`: 위 세 client가 공유하는 FastAPI API, SQLModel 모델, PostgreSQL 연결 및 Alembic migration을 담당합니다.

## 환경 변수와 PostgreSQL (WSL Ubuntu)

이 PoC의 기본 개발 DB는 WSL Ubuntu에 설치한 PostgreSQL입니다. 프로젝트 루트에서 예시 파일을 복사해 `.env`를 생성합니다.

```bash
cp .env.example .env
```

`.env`의 예시 비밀번호를 로컬 `postgres` 계정 비밀번호로 바꿉니다.

```dotenv
DATABASE_URL=postgresql+psycopg://postgres:your_password@localhost:5432/hoengseong_childcare
```

백엔드는 `backend/app/core/config.py`에서 루트 `.env`의 `DATABASE_URL`을 읽고, SQLModel/SQLAlchemy 엔진이 이 URL로 PostgreSQL에 연결합니다. `.env`에는 비밀번호가 포함되므로 Git에 올리지 마십시오. 저장소에는 실제 비밀번호가 없는 `.env.example`만 커밋합니다.

PostgreSQL을 시작합니다.

```bash
sudo service postgresql start
```

DB를 생성합니다. PostgreSQL 명령을 실행할 때 작업 디렉터리 권한 경고를 피하도록 `/tmp`로 이동합니다.

```bash
cd /tmp
sudo -u postgres createdb hoengseong_childcare
```

`postgres` 계정 비밀번호를 설정합니다. 실제 비밀번호는 README나 `.env.example`에 기록하지 않습니다.

```bash
sudo -u postgres psql
```

`psql` 프롬프트에서 다음 SQL과 종료 명령을 실행합니다.

```sql
ALTER USER postgres WITH PASSWORD 'your_secure_local_password';
\q
```

DB 연결을 테스트합니다. 비밀번호 요청 시 `.env`에 설정한 비밀번호를 입력합니다.

```bash
psql -h localhost -U postgres -d hoengseong_childcare
```

위 `sudo`, DB 생성, 비밀번호 변경 명령은 사용자가 WSL Ubuntu에서 직접 실행해야 합니다. Docker PostgreSQL을 선택적으로 사용할 수도 있지만, 이 문서의 기본 절차는 WSL에 직접 설치한 PostgreSQL을 기준으로 합니다.

## Backend 실행

Python 3.11 이상이 필요합니다.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API 문서는 `http://localhost:8000/docs`에서 확인합니다.

실제 휴대전화에서 접근할 때는 필요에 따라 모든 인터페이스에서 수신하도록
실행합니다.

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

현재 API:

- `GET /health`
- `POST /children/age-preview`
- `POST /auth/signup`
- `POST /auth/login`
- `POST /auth/logout`
- `GET /me`
- `POST /children`
- `GET /children/{child_id}`
- `PUT /children/{child_id}/condition-profile`
- `GET /children/{child_id}/recommendations`
- `GET /recommendation-items/{item_type}/{item_id}`
- `GET /sample-services`

테스트:

```powershell
cd backend
pytest
```

### 1차 PoC smoke test 상태

실행 중인 백엔드와 PostgreSQL을 대상으로 다음 명령의 성공을 확인했습니다.

```bash
cd backend
python scripts/smoke_api.py --base-url http://localhost:8000 --cleanup
```

`SMOKE TEST PASSED`는 signup → login → me → recommendations → recommendation
detail → logout 흐름이 끝까지 성공했음을 의미합니다. 이 스크립트는 PoC 수동
검증 도구이며 부하, 보안, 장애 복구 등을 다루는 운영 테스트가 아닙니다.

## Mobile 실행

시스템 기본 Node 12에서는 Expo를 실행할 수 없습니다. 모바일 실행 전에 Node
20 LTS를 선택하십시오. 현재 Expo SDK 57 의존성은 Node 20.19.4 이상을
요구하므로 `node -v` 결과도 함께 확인합니다.

```bash
nvm install 20
nvm use 20
node -v

cd mobile
npm install
npm run start
```

API 기본 URL은 `http://localhost:8000`이며
`EXPO_PUBLIC_API_BASE_URL`로 변경할 수 있습니다. 실제 스마트폰의 Expo Go에서
`localhost`는 스마트폰 자신을 가리키므로 백엔드에 연결되지 않을 수 있습니다.
이 경우 PC 또는 WSL에 접근 가능한 내부 IP를 설정하고 백엔드를
`uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`로 실행합니다. Android
에뮬레이터는 환경에 따라 `http://10.0.2.2:8000`을 사용할 수 있습니다.

```bash
EXPO_PUBLIC_API_BASE_URL=http://192.168.x.x:8000 npm run start
```

준비된 화면:

- `LoginScreen`: 로그인 유지 선택 시에만 SecureStore에 token 저장
- `SignupScreen`: 계정·자녀·자가 선택 조건 등록 후 로그인 화면 이동
- `MainScreen`: 자녀 정보 카드와 신청 가능·예정 추천 목록
- `ServiceDetailScreen`: 내용, 조건, 기간, 링크, 연락처

앱 시작 시 저장된 token이 있으면 `/me`로 검증합니다. 로그인 유지를 선택하지
않은 token은 메모리에만 보관하므로 앱을 재실행하면 다시 로그인해야 합니다.
로그인 유지가 선택된 token은 SecureStore에 저장합니다. 현재 방식은 PoC
수준이며 운영 전 보안 저장소와 세션 정책을 별도로 검토해야 합니다.

## Admin web

admin-web은 외부 기관 제공용이 아니라 당사 내부 운영자용입니다. 현재 저장소에
소스가 없으므로 별도 구현·실행하지 않습니다.

## CLI 실행 예시

CLI는 backend 가상환경과 `DATABASE_URL`을 사용하며 migration 적용 후 실행합니다.

```powershell
cd backend
python -m app.cli.commands db-health
python -m app.cli.commands seed-services
python -m app.cli.commands list-services
python -m app.cli.commands approve-service --item-type welfare --item-id 1
python -m app.cli.commands close-service --item-type welfare --item-id 1
python -m app.cli.commands run-matching --child-id 1
```

`run-matching`은 아직 placeholder이며 실제 추천은 인증된 API에서 단순 규칙으로 조회합니다.

## 개인정보 원칙

자녀 모델은 별칭, 출생일, 시군구 수준 지역, 단순 가구 조건만 사용합니다. 주민등록번호, 소득증빙, 건강정보, 상세주소 필드는 포함하지 않습니다.

## GitHub 업로드 전 확인

Git에 포함할 파일:

- `backend/app/`, `backend/alembic/`, `backend/scripts/`, `backend/pyproject.toml`, `backend/alembic.ini`, 백엔드 문서 파일
- `mobile/App.tsx`, `mobile/index.ts`, `mobile/app.json`, `mobile/package.json`, `mobile/package-lock.json`, `mobile/tsconfig.json`, `mobile/src/`
- 루트 `README.md`, `.gitignore`, `.env.example`, `.nvmrc`, `docker-compose.yml`, 보안/고지 문서

Git에서 제외할 파일:

- `.env`, `**/.env`, `.env.local` 등 실제 환경 변수 파일
- `backend/.venv/`, `mobile/node_modules/`, `mobile/.expo/`
- `__pycache__/`, `.pytest_cache/`, `.cache/`, 빌드 산출물, 로그 파일
- PostgreSQL 데이터 디렉터리와 로컬 DB 파일 (`pgdata/`, `postgres-data/`, `*.db`, `*.sqlite*`)
- 로컬 도구 메타데이터 (`.agents/`, `.codex/`)

처음 GitHub에 올릴 때는 다음 순서로 직접 실행하십시오. 현재 작업에서는 `git add`, `git commit`, `git push`를 실행하지 않았습니다.

```bash
git init
git status --short
git add .
git status --short
git commit -m "Initial commit"
git branch -M main
git remote add origin <your-github-repository-url>
git push -u origin main
```

`git add .` 이후 상태에 `.env`, `.venv`, `node_modules`, `.expo`, 로그, DB 데이터 파일이 보이면 커밋하지 말고 `.gitignore`를 먼저 수정하십시오.

## 아직 구현하지 않은 범위

- 운영 수준 인증, OAuth, 본인인증, 이메일 인증과 운영 감사 로그
- 완성형 관리자 CMS 및 관리자 mutation API
- 복지로, 정부24, 예방접종 등 실제 외부 API 연동
- LLM 기반 URL 추출
- 실제 푸시 알림 발송
- 소득증빙·건강정보 등 민감정보 처리
- 신청기간 상태 전체 판정과 정교한 가구 조건 매칭
- 앱스토어 배포, 운영 인프라 및 보안 강화
