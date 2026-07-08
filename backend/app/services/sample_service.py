"""seed JSON에서 샘플 서비스를 읽는 기능."""

import json
from functools import lru_cache
from pathlib import Path

from app.schemas.service import SampleService


SEED_FILE = Path(__file__).resolve().parent.parent / "seed" / "sample_services.json"


@lru_cache(maxsize=1)
def load_sample_services() -> tuple[SampleService, ...]:
    """정적 샘플 데이터를 검증한 뒤 메모리에 캐시합니다."""

    with SEED_FILE.open(encoding="utf-8") as file:
        raw_services = json.load(file)
    return tuple(SampleService.model_validate(item) for item in raw_services)
