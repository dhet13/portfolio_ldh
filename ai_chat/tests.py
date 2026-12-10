import json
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


class CredentialContextTests(TestCase):
    def test_seeded_credentials_newest_first_in_context(self):
        from core.models import Credential
        names = list(Credential.objects.values_list("name", flat=True))
        self.assertEqual(names[0], "AI_TOP_100 2026 Finalist")  # 시드 데이터, 최신순
        self.assertEqual(sum(c.hours or 0 for c in Credential.objects.all()), 1068)
        self.assertIn("920시간", get_portfolio_context_for_ai()["credentials"])


class AnswerEventsTests(TestCase):
    def _events(self, chunks):
        from unittest import mock
        from ai_chat import services
        with mock.patch.object(services, "generate_ai_response_stream", return_value=iter(chunks)):
            return list(services.answer_events("q", {}))

    def test_marker_split_across_chunks_and_cards_from_db(self):
        from core.models import Credential
        cred = Credential.objects.get(name="AI_TOP_100 2026 Finalist")
        events = self._events(["AI 경험이 있습니다.", "\n§cr", f"ed-{cred.pk},exp-99999"])
        text = "".join(e.get("chunk", "") for e in events)
        self.assertEqual(text.strip(), "AI 경험이 있습니다.")
        a2ui = events[-1]["a2ui"]
        comps = a2ui[1]["updateComponents"]["components"]
        titles = [c["text"] for c in comps if c["id"].startswith("title")]
        self.assertEqual(titles, ["AI_TOP_100 2026 Finalist"])  # 없는 exp-99999는 건너뜀

    def test_no_marker_no_cards(self):
        events = self._events(["답변만 ", "있음"])
        self.assertEqual(events, [{"chunk": "답변만 "}, {"chunk": "있음"}])


class ModelParamsTests(SimpleTestCase):
    def test_params_by_model_family(self):
        from ai_chat.services import _model_params
        self.assertEqual(_model_params("gpt-4o-mini")["max_tokens"], 800)
        p = _model_params("gpt-6.1-terra")
        self.assertNotIn("temperature", p)
        self.assertEqual(p["extra_body"]["reasoning_effort"], "low")


class MarkdownCheckTests(SimpleTestCase):
    def test_flags_markdown(self):
        self.assertIn("마크다운 기호", check_answer("**강조** 입니다"))
        self.assertIn("마크다운 기호", check_answer("[GitHub](https://github.com/x)"))
        self.assertEqual(check_answer("주소: https://github.com/x"), [])


class PersonaContextTests(TestCase):
    def test_persona_in_context_and_default(self):
        from core.models import Profile
        self.assertEqual(get_portfolio_context_for_ai()["persona"], "없음")  # 자료가 없으면 기존과 같은 동작
        Profile.objects.create(name="홍길동", english_name="H", introduce="i", birth_date=date(1990, 1, 1),
                               email="a@b.c", phone="010", ai_persona="창업 실패에서 배운 점")
        self.assertIn("창업 실패", get_portfolio_context_for_ai()["persona"])


class SendMessageLimitTests(TestCase):
    def test_rejects_too_long_input(self):
        r = self.client.post('/chat/send/', json.dumps({'message': 'a' * 501}), content_type='application/json')
        self.assertEqual(r.status_code, 400)

    def test_site_daily_limit(self):
        from ai_chat import views
        from ai_chat.models import ChatSession, ChatConversation
        s = ChatSession.objects.create(session_key='x')
        ChatConversation.objects.bulk_create(
            [ChatConversation(session=s, user_question='q', ai_response='a') for _ in range(views.DAILY_SITE_LIMIT)])
        r = self.client.post('/chat/send/', json.dumps({'message': '안녕하세요'}), content_type='application/json')
        self.assertEqual(r.status_code, 429)
