from datetime import date

from django.db import migrations

# 2026-12-10 요청: 새 이력서(Supabase resumes/에 업로드)로 교체, 자기소개 한 문단 축약, FinBoost 모듈 4·5 통합.
# 이전 자기소개 원문은 작업 기록에 백업. 되돌리기는 관리자 화면에서.
NEW_RESUME = "resumes/20261210_resume_ldh.pdf"
NEW_INTRO = (
    "e스포츠 플랫폼 창업부터 모바일 게임 사업 PM까지, 8년 11개월 동안 아이디어를 제품으로 만들고 숫자로 검증해 온 "
    "프로덕트 매니저 이동혁입니다. 창업 실패에서 IT 기획과 빠른 검증·비용 관리의 중요성을 배웠고, '9UP 프로야구'에서는 "
    "DAU·ROAS 추적으로 마케팅 비용을 80% 줄이고 유료 재화 구조를 고쳐 단품 구매를 3~5% 늘렸습니다. 지금은 AI를 협업 "
    "동료로 두고, 무엇을 만들지 정의한 뒤 직접 구현하고 테스트로 검증하는 방식으로 일합니다."
)


def forwards(apps, schema_editor):
    Profile = apps.get_model("core", "Profile")
    Credential = apps.get_model("core", "Credential")

    profile = Profile.objects.first()
    if profile:
        profile.resume_file = NEW_RESUME
        profile.introduce = NEW_INTRO
        profile.save(update_fields=["resume_file", "introduce"])

    Credential.objects.filter(name__in=["FinBoost Academy 개발자 과정 모듈4", "FinBoost Academy 개발자 과정 모듈5"]).delete()
    Credential.objects.get_or_create(
        name="FinBoost Academy 개발자 과정 (모듈 4·5)",
        defaults=dict(
            kind="교육", organization="한국핀테크지원센터",
            start_date=date(2025, 10, 18), end_date=date(2025, 11, 14), hours=28,
            description="모듈4 AI/ML을 위한 클라우드 활용 · 모듈5 A2A 프로토콜 및 다중 에이전트 협업 (각 실습 프로젝트 포함)",
        ),
    )


class Migration(migrations.Migration):
    dependencies = [("core", "0009_seed_credentials")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
