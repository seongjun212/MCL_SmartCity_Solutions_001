"""실행 중인 PoC API의 회원가입부터 로그아웃까지 수동 검증합니다."""

import argparse
import secrets
import sys
from datetime import UTC, datetime

import httpx
from sqlmodel import Session

from app.core.database import engine
from app.services.smoke_cleanup import cleanup_smoke_user


class SmokeFailure(RuntimeError):
    pass


def main() -> int:
    parser = argparse.ArgumentParser(description="아이키움 PoC API 수동 smoke test")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="성공 후 이 실행에서 만든 smoke+ 계정 데이터만 삭제",
    )
    args = parser.parse_args()
    unique = datetime.now(UTC).strftime("%Y%m%d%H%M%S%f") + secrets.token_hex(2)
    email = f"smoke+{unique}@example.com"
    child_label = datetime.now(UTC).strftime("%Y%m%d%H%M")
    token: str | None = None
    user_id: int | None = None
    child_id: int | None = None

    def call(
        client: httpx.Client,
        stage: str,
        method: str,
        path: str,
        **kwargs,
    ) -> dict:
        try:
            response = client.request(method, path, **kwargs)
        except httpx.HTTPError as error:
            raise SmokeFailure(f"{stage}: request failed: {error}") from error
        if not response.is_success:
            raise SmokeFailure(
                f"{stage}: HTTP {response.status_code}: {response.text}"
            )
        print(f"[OK] {stage}")
        return response.json()

    try:
        with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=15.0) as client:
            signup = call(
                client,
                "signup",
                "POST",
                "/auth/signup",
                json={
                    "email": email,
                    "password": "smoke-test-password",
                    "display_name": "Smoke Test Parent",
                    "child": {
                        "nickname": f"Smoke Test Child {child_label}",
                        "birth_date": "2024-03-12",
                        "region": "횡성군",
                        "household_conditions": ["multi_child"],
                    },
                },
            )
            user_id = signup["user_id"]
            child_id = signup["child_id"]
            login = call(
                client,
                "login",
                "POST",
                "/auth/login",
                json={"email": email, "password": "smoke-test-password"},
            )
            token = login["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            me = call(client, "get me", "GET", "/me", headers=headers)
            if child_id not in {child["id"] for child in me.get("children", [])}:
                raise SmokeFailure("get me: signup child_id is missing from children")
            recommendations = call(
                client,
                "get recommendations",
                "GET",
                f"/children/{child_id}/recommendations",
                headers=headers,
            )
            items = recommendations.get("items", [])
            if items:
                first = items[0]
                call(
                    client,
                    "get recommendation detail",
                    "GET",
                    f"/recommendation-items/{first['item_type']}/{first['id']}",
                )
            else:
                print("[WARN] recommendations is empty; check seed/approval/age/date settings")
            call(client, "logout", "POST", "/auth/logout", headers=headers)
        print(f"Created smoke data: user_id={user_id}, child_id={child_id}, email={email}")
        print("SMOKE TEST PASSED")
        if args.cleanup:
            try:
                with Session(engine) as session:
                    cleanup = cleanup_smoke_user(session, email)
                if cleanup is None:
                    print(
                        "SMOKE TEST PASSED; CLEANUP FAILED: "
                        f"created email was not found in configured DB ({email})"
                    )
                else:
                    print(
                        "SMOKE CLEANUP PASSED: "
                        f"email={cleanup.email}, user_id={cleanup.user_id}, "
                        f"children={cleanup.child_count}, sessions={cleanup.session_count}"
                    )
            except Exception as error:  # cleanup failure must not hide API-flow success
                print(f"SMOKE TEST PASSED; CLEANUP FAILED: {error}", file=sys.stderr)
        return 0
    except (SmokeFailure, KeyError, TypeError) as error:
        print(f"Created smoke data: user_id={user_id}, child_id={child_id}, email={email}")
        print(f"SMOKE TEST FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
