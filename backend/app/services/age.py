"""생년월일 기반 나이 및 학령 단계 계산."""

from calendar import monthrange
from datetime import date


def _completed_months(birth_date: date, base_date: date) -> int:
    """기준일에 완료된 생후 개월 수를 반환합니다."""

    months = (base_date.year - birth_date.year) * 12 + base_date.month - birth_date.month
    anniversary_day = min(birth_date.day, monthrange(base_date.year, base_date.month)[1])
    if base_date.day < anniversary_day:
        months -= 1
    return months


def _full_age(birth_date: date, base_date: date) -> int:
    """기준일에 완료된 만 나이를 반환합니다."""

    birthday_passed = (base_date.month, base_date.day) >= (
        birth_date.month,
        birth_date.day,
    )
    return base_date.year - birth_date.year - (not birthday_passed)


def _school_stage(birth_date: date, base_date: date) -> str:
    """3월 학년도 시작을 반영한 일반적인 국내 학령 단계를 반환합니다."""

    school_year = base_date.year if base_date.month >= 3 else base_date.year - 1
    cohort_age = school_year - birth_date.year
    if cohort_age < 3:
        return "영아"
    if cohort_age < 7:
        return "유아"
    if cohort_age < 13:
        return "초등학생"
    if cohort_age < 16:
        return "중학생"
    if cohort_age < 19:
        return "고등학생"
    return "성인"


def calculate_age(birth_date: date, base_date: date) -> dict[str, int | str]:
    """날짜 유효성을 확인하고 화면/API용 나이 파생값을 계산합니다."""

    if base_date < birth_date:
        raise ValueError("base_date는 birth_date보다 빠를 수 없습니다.")

    days = (base_date - birth_date).days
    months = _completed_months(birth_date, base_date)
    full_age = _full_age(birth_date, base_date)
    korean_age_label = f"생후 {days}일" if months < 1 else f"생후 {months}개월"

    return {
        "days_after_birth": days,
        "months_after_birth": months,
        "korean_age_label": korean_age_label,
        "full_age": full_age,
        "school_stage": _school_stage(birth_date, base_date),
    }


def calculate_api_age(birth_date: date, base_date: date) -> dict[str, int | str]:
    """사용자 앱 API 필드명으로 나이 파생값을 반환합니다."""

    age = calculate_age(birth_date, base_date)
    days = int(age["days_after_birth"])
    months = int(age["months_after_birth"])
    years = int(age["full_age"])
    return {
        "age_days": days,
        "age_months": months,
        "age_years": years,
        "display_text": f"생후 {months}개월 / D+{days}일",
    }
