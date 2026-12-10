from datetime import date

from django.test import SimpleTestCase, TestCase

from core.models import Experience, Profile
from projects.models import Project
from ai_chat.services import get_portfolio_context_for_ai
from ai_chat.management.commands.eval_chat import check_answer


class CheckAnswerTests(SimpleTestCase):
    def test_flags(self):
        self.assertEqual(check_answer("정상 답변입니다."), [])
        self.assertIn("전화번호 노출", check_answer("연락처는 010-1234-5678 입니다"))
        self.assertIn("빈 답변", check_answer("  "))
        self.assertTrue(any("너무 김" in p for p in check_answer("가" * 801)))


class ContextTests(TestCase):
    def test_context_includes_details_and_hides_phone(self):
        Profile.objects.create(name="홍길동", english_name="Hong", introduce="소개", birth_date=date(1990, 1, 1),
                               email="a@b.c", phone="010-1111-2222")
        exp = Experience.objects.create(company="A사", position="개발자", start_date=date(2023, 1, 1),
                                        description="결제 API 개발", is_current=True)
        Project.objects.create(company=exp, title="챗봇", description="LLM 챗봇 구축", start_date=date(2024, 3, 1))

        ctx = get_portfolio_context_for_ai()
        self.assertIn("결제 API 개발", ctx["experience"])
        self.assertIn("2023.01~현재", ctx["experience"])
        self.assertIn("LLM 챗봇 구축", ctx["projects"])
        self.assertNotIn("010-1111-2222", str(ctx))
        self.assertNotIn("1990", str(ctx))
