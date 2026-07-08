# 아이키움 PoC 백엔드

## Python 및 개발 의존성

정식 릴리스 Python 3.11.x 이상을 권장합니다. 현재 확인된 Python
3.11.0rc1에서도 동작할 수 있지만 release candidate는 장기적인 개발·CI
기준으로 적합하지 않습니다. 가능하면 최신 정식 3.11 패치 버전 이상으로
가상환경을 다시 만드십시오.

백엔드 디렉터리에서 운영 및 개발/테스트 의존성을 설치합니다.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
python -m pip check
```

Windows PowerShell의 활성화 명령은 `.\.venv\Scripts\Activate.ps1`입니다.
`dev` extra에는 `pytest`와 FastAPI `TestClient`가 사용하는 `httpx`가
포함되어 있습니다.

## Alembic 초기 스키마

Alembic은 루트 `.env`의 `DATABASE_URL`을 사용합니다. `alembic/env.py`가
`app.models`를 먼저 import한 뒤 `SQLModel.metadata`를 `target_metadata`로
지정하므로 다음 테이블이 autogenerate 대상에 등록됩니다.

- `children`
- `user_condition_profiles`
- `welfare_services`
- `local_programs`
- `service_match_results`
- `users`
- `user_sessions`

현재 저장소에는 초기 revision `20260703_0001`이 이미 있습니다. 새 초기
revision을 중복 생성하지 말고, 먼저 DB와 revision 상태를 확인합니다.

```bash
alembic heads
alembic history
alembic current
```

빈 DB에서는 `alembic current`가 revision을 출력하지 않는 것이 정상입니다.
초기 revision을 적용하고 결과를 확인합니다.

```bash
alembic upgrade head
alembic current
alembic heads
alembic history
```

기존 초기 DB도 최신 서비스 활성 여부 컬럼을 사용하려면 항상 `head`까지
upgrade해야 합니다.

테이블도 직접 확인하려면 다음 명령을 사용할 수 있습니다.

```bash
psql "$DATABASE_URL" -c '\dt'
```

단, SQLAlchemy URL이 `postgresql+psycopg://` 형식이면 `psql`에는 `+psycopg`를
제거한 PostgreSQL 접속 URL을 전달해야 합니다.

### 초기 revision 파일이 없는 경우

`alembic/versions/`가 비어 있고 DB에도 테이블과 revision이 없을 때만 다음
순서로 초기 revision을 생성합니다.

```bash
alembic heads
alembic history
alembic current
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
alembic current
```

생성된 migration의 `upgrade()`가 위 5개 테이블을 모두 포함하는지 검토한
후 적용하십시오. 이미 적용된 revision 파일을 삭제하거나 다시 생성하면
DB 이력과 코드가 어긋날 수 있습니다.

## 테스트

테스트는 외부 PostgreSQL 대신 메모리 SQLite와 dependency override를
사용하므로 로컬 DB 테이블 생성 전에도 실행할 수 있습니다.

```bash
python -m pytest
```

최소 회귀 범위에는 `app.main` import, `GET /health`,
자녀 등록·조회·조건 프로필·추천 API, 샘플 JSON 검증, seed 중복 방지, CLI
항목 유형 검증이 포함됩니다. API 테스트는 메모리 SQLite를 사용합니다.

## 사용자 앱 API

개발 서버를 실행합니다.

```bash
python -m uvicorn app.main:app --reload
```

자녀 나이 미리보기는 데이터를 저장하지 않으며 기준일을 생략하면 서버의
현재 날짜를 사용합니다.

```bash
curl -X POST http://localhost:8000/children/age-preview \
  -H "Content-Type: application/json" \
  -d '{"birth_date":"2024-03-12"}'
```

회원가입은 계정, 첫 자녀, 자가 선택 조건 프로필을 함께 저장하며 자동
로그인하지 않습니다. 비밀번호는 PBKDF2-HMAC-SHA256으로 salt와 함께
hash 처리됩니다.

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"parent@example.com","password":"test-password","display_name":"보호자","child":{"nickname":"첫째","birth_date":"2024-03-12","region":"횡성군","household_conditions":["multi_child"]}}'
```

로그인 후 반환된 token을 이후 자녀 API의 Bearer token으로 사용합니다.

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"parent@example.com","password":"test-password"}'

curl http://localhost:8000/me \
  -H "Authorization: Bearer $TOKEN"
```

민감정보 없이 로그인 사용자의 자녀를 추가·조회할 수 있습니다. 다른
사용자의 자녀 ID는 `404`를 반환합니다.

```bash
curl -X POST http://localhost:8000/children \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"nickname":"둘째","birth_date":"2025-01-01","region":"횡성군","household_conditions":["multi_child"]}'

curl http://localhost:8000/children/1 \
  -H "Authorization: Bearer $TOKEN"
```

조건 프로필은 같은 자녀 ID로 다시 호출하면 갱신됩니다. 허용 조건은
`multi_child`, `single_parent`, `dual_income`, `multicultural`, `low_income`,
`veteran`입니다.

```bash
curl -X PUT http://localhost:8000/children/1/condition-profile \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"household_conditions":["multi_child","single_parent"]}'
```

승인·활성·연령 조건을 충족하고 신청 중이거나 신청 예정인 복지서비스와
지역 프로그램을 함께 조회합니다. 마감 항목도 확인할 때는
`?include_closed=true`를 사용합니다.

```bash
curl http://localhost:8000/children/1/recommendations \
  -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/recommendation-items/welfare/1
curl -X POST http://localhost:8000/auth/logout \
  -H "Authorization: Bearer $TOKEN"
```

PoC 세션 token은 30일 만료의 무작위 token이며 DB에서 활성 상태를
관리합니다. token rotation, brute-force 방어, 계정 복구, 본인인증, 이메일
인증, OAuth 및 운영 수준의 감사 로그는 포함하지 않습니다.

## 모바일 앱 흐름

모바일 앱은 `LoginScreen`, `SignupScreen`, `MainScreen`,
`ServiceDetailScreen`으로 구성됩니다. 회원가입 후 로그인 화면으로 돌아가며,
로그인 유지 선택 시에만 token을 `expo-secure-store`에 저장합니다. 선택하지
않으면 App 메모리에만 보관되어 앱 재실행 시 다시 로그인해야 합니다.

앱 시작 시 저장 token이 있으면 `/me`로 검증합니다. 메인 화면은 첫 자녀의
나이·거주지·출생일과 추천 목록을 표시하고, 목록 선택 시 상세 내용·대상
조건·신청 기간·링크·연락처를 조회합니다.

시스템 기본 Node 12에서는 Expo를 실행할 수 없습니다. Node 20 LTS를 사용하되,
현재 Expo SDK 57 의존성이 요구하는 20.19.4 이상인지 `node -v`로 확인합니다.

```bash
nvm install 20
nvm use 20
node -v

cd ../mobile
npm install
npm run start
```

API 기본 URL은 `http://localhost:8000`입니다. 실제 스마트폰의 Expo Go에서
`localhost`는 스마트폰 자신이므로 연결되지 않을 수 있습니다. 이때는 PC 또는
WSL에 접근 가능한 내부 IP를 사용하고 백엔드를 다음처럼 실행합니다.

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
EXPO_PUBLIC_API_BASE_URL=http://192.168.x.x:8000 npm run start
```

로그인 유지가 true이면 token을 SecureStore에 저장합니다. false이면 메모리에만
두므로 앱 재실행 시 다시 로그인해야 합니다. 현재는 PoC 수준이며 운영 보안
저장소와 세션 정책 검토가 별도로 필요합니다.

## 시연용 전체 API 흐름

현재 1차 PoC는 다음 명령의 실행 결과로 `SMOKE TEST PASSED`를 확인했습니다.
이는 실행 중인 백엔드와 PostgreSQL을 대상으로 아래 흐름이 한 번 끝까지
성공했다는 의미입니다.

- signup
- login
- me
- recommendations
- recommendation detail
- logout

PostgreSQL을 시작합니다.

```bash
sudo service postgresql start
```

첫 번째 터미널에서 가상환경을 활성화하고 migration과 샘플 데이터를 확인한
뒤 API를 실행합니다.

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
alembic current
python -m app.cli.commands seed-services
python -m app.cli.commands list-services
uvicorn app.main:app --reload
```

다른 터미널에서 회원가입 → 로그인 → `/me` → 추천 → 첫 상세 → 로그아웃
흐름을 실행합니다.

```bash
cd backend
source .venv/bin/activate
python scripts/smoke_api.py --base-url http://localhost:8000
python scripts/smoke_api.py --base-url http://localhost:8000 --cleanup
```

`SMOKE TEST PASSED`는 위 PoC API 흐름의 수동 검증 성공을 뜻하며, 부하·보안·장애
복구·브라우저/기기 호환성을 검증하는 운영 테스트 통과를 뜻하지 않습니다.
`smoke_api.py`는 자동화된 운영 테스트가 아닌 PoC 수동 시연 검증 도구입니다.
매번 고유한
`smoke+<timestamp>@example.com` 이메일, `Smoke Test Parent` 표시 이름,
`Smoke Test Child <timestamp>` 자녀 별명을 사용합니다. 기본 실행은 생성한
데이터를 남기고 ID와 이메일을 출력합니다. `--cleanup`은 같은 backend
`.env` DB에서 이번 실행이 만든 정확한 이메일만 정리합니다. API 검증 성공 후
cleanup만 실패하면 smoke 성공과 cleanup 실패를 별도로 출력합니다.

수동으로 확인하거나 정리할 수 있습니다. 일괄 정리는 기본 dry-run이며
`--yes`를 명시해야 삭제합니다.

```bash
python -m app.cli.commands list-smoke-users
python -m app.cli.commands cleanup-smoke-user --email 'smoke+20260706120000@example.com'
python -m app.cli.commands cleanup-smoke-users --email-prefix 'smoke+'
python -m app.cli.commands cleanup-smoke-users --email-prefix 'smoke+' --yes
```

이 명령은 `smoke+` 계정만 허용하는 PoC/개발용 도구입니다. 일반 사용자,
전체 테이블, schema에는 삭제 연산을 제공하지 않습니다.
정리 순서는 해당 사용자의 `user_sessions` → `user_condition_profiles` →
`service_match_results` → `children` → `users`이며 하나의 정확한 이메일 또는
목록에 출력된 `smoke+` 계정만 대상으로 합니다.

추천 목록이 비어 있으면 다음을 순서대로 확인합니다.

- `seed-services`를 실행했는가?
- `review_status`가 `approved`인가?
- `is_active`가 true이고 기존 `status`가 활성 상태인가?
- 자녀 `age_months`가 `min_age_months`와 `max_age_months` 사이인가?
- 신청 기간이 현재 날짜 기준 `open` 또는 `upcoming`인가?

실제 PostgreSQL 통합 테스트는 명시적으로만 실행됩니다. 기본 pytest에서는
skip하며, 테스트가 만든 사용자·세션·자녀·조건 프로필만 종료 시 정리합니다.
통합 테스트 이메일은 `postgres-test+`로 식별되며 DB drop, schema reset,
TRUNCATE를 수행하지 않습니다. 현재 범위는 signup, login, `/me`, 추천 응답,
첫 상세 응답입니다.

```bash
RUN_POSTGRES_TESTS=1 python -m pytest app/tests/test_postgres_integration.py -q
```

## 내부 운영 CLI

CLI는 당사 개발자와 내부 운영 담당자를 위한 도구입니다. 루트 `.env`의
`DATABASE_URL`을 사용하며, 명령 실행 전에 최신 migration을 적용합니다.

```bash
alembic upgrade head
python -m app.cli.commands db-health
python -m app.cli.commands seed-services
python -m app.cli.commands list-services
python -m app.cli.commands approve-service --item-type welfare --item-id 1
python -m app.cli.commands approve-service --item-type local_program --item-id 1
python -m app.cli.commands close-service --item-type welfare --item-id 1
python -m app.cli.commands close-service --item-type local_program --item-id 1
python -m app.cli.commands run-matching --child-id 1
python -m app.cli.commands list-orphan-children
python -m app.cli.commands assign-child-owner --child-id 1 --user-id 1
python -m app.cli.commands list-smoke-users
python -m app.cli.commands cleanup-smoke-user --email 'smoke+...@example.com'
```

`seed-services`는 복지서비스의 `source_id`, 지역 프로그램의 `title + provider`
조합을 기준으로 중복 삽입을 막고 샘플 승인·상세 필드를 동기화합니다.
승인된 신청 중 welfare와 신청 예정 local_program 샘플이 각각 포함됩니다.
`close-service`는 해당 행의
`is_active`를 `false`로 변경합니다. `run-matching`은 현재 placeholder이며
추천 또는 자격 판정을 수행하지 않습니다.

### 무소유 자녀 데이터 처리 정책

인증 도입 전에 생성되어 `user_id`가 null인 자녀는 앱 API에서 어떤 사용자에게도
노출하지 않습니다. 신규 `POST /children`은 인증 사용자 소유로만 생성됩니다.
개발·시연 데이터 정리가 필요한 경우에만 내부 CLI로 목록을 확인하고 기존
사용자에게 연결합니다. `assign-child-owner`는 이미 소유자가 있는 자녀를
재할당하지 않으며 운영용 계정 관리 기능이 아닙니다.

## 오픈소스 라이선스 고지

사용 오픈소스 라이브러리의 라이선스 고지는
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)를 참고하십시오. 현재 문서는
PoC 단계의 내부 검토용 초안이며, 납품 또는 상용화 전에 별도의 법무 및
오픈소스 컴플라이언스 검토가 필요합니다.

npm audit 및 PoC 인증 보안 한계는 프로젝트 루트의
[`SECURITY_NOTES.md`](SECURITY_NOTES.md)를 참고하십시오. 현재 audit 결과는
moderate 10건, high/critical 0건이며 `npm audit fix --force`는 실행하지
않았습니다.

## Admin web 상태

현재 작업 트리에는 `admin-web` 소스와 `package.json`이 없습니다. 향후 당사
내부 운영자용 대시보드로 확장할 수 있으나, 현재 PoC 시연과 데이터 운영은
내부 CLI를 우선합니다. 데이터 등록·승인·비활성화·점검은 CLI로 수행합니다.
소스가 없거나 미완성인 상태는 현재 PoC 범위에서 허용하며, 외부 지자체나
기관에 제공하는 CMS가 아닙니다. 이번 단계에서는 완성형 CMS를 만들지 않습니다.

## 이번 PoC에서 제외한 범위

실제 복지로·정부24·예방접종 API 연동, LLM URL 추출, 실제 푸시 발송,
OAuth·소셜 로그인·본인인증·이메일 인증, 완성형 관리자 CMS, 증빙 업로드,
고도화된 추천 매칭 및 실제 자격판정은 구현하지 않습니다. 주민등록번호,
상세주소, 건강정보, 실제 소득금액도 수집하지 않습니다.
