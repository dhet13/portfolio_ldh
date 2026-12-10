from datetime import date

from django.db import migrations

# 2026-12 기준 수료증·확인원으로 확인한 항목. 이후 추가는 관리자 화면에서.
ROWS = [
    ("수상", "AI_TOP_100 2026 Finalist", "kakao impact 주최 · 과학기술정보통신부·kakao 후원", None, date(2026, 11, 19), None, "본선 진출"),
    ("교육", "NIPA-Google Study Jam PBL 기반 프로젝트 (1기)", "정보통신산업진흥원 · 수도권 ICT이노베이션스퀘어", date(2026, 4, 20), date(2026, 6, 2), 120, ""),
    ("교육", "AI 활용 파이썬 프로덕트 개발 과정", "멋쟁이사자처럼 (고용24 등록)", date(2025, 7, 29), date(2026, 1, 28), 920, "AI 활용 풀스택 파이썬 개발"),
    ("교육", "FinBoost Academy 개발자 과정 모듈5", "한국핀테크지원센터", date(2025, 11, 8), date(2025, 11, 14), 14, "A2A 프로토콜 및 다중 에이전트 협업 + 실습 프로젝트"),
    ("교육", "FinBoost Academy 개발자 과정 모듈4", "한국핀테크지원센터", date(2025, 10, 18), date(2025, 10, 24), 14, "AI/ML을 위한 클라우드 활용 + 실습 프로젝트"),
]


def seed(apps, schema_editor):
    Credential = apps.get_model("core", "Credential")
    for kind, name, org, start, end, hours, desc in ROWS:
        Credential.objects.get_or_create(
            name=name,
            defaults=dict(kind=kind, organization=org, start_date=start, end_date=end, hours=hours, description=desc),
        )


class Migration(migrations.Migration):
    dependencies = [("core", "0008_credential")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
