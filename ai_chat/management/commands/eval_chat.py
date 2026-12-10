"""
챗봇 답변 점검 하네스.
질문 목록(ai_chat/eval_questions.txt)을 실제 챗봇 로직으로 돌려 답변을 표로 모으고 자동 점검합니다.

사용: python manage.py eval_chat --out report.md [--context context.json]
  --context: DB 대신 쓸 포트폴리오 정보 JSON(profile/skills/experience/education/projects 키)
"""
import json
import re
from pathlib import Path

from django.core.management.base import BaseCommand

from ai_chat import services

QUESTIONS = Path(__file__).resolve().parents[2] / "eval_questions.txt"
MAX_CHARS = 800


def check_answer(answer: str) -> list:
    """자동으로 잡을 수 있는 문제만 표시합니다. 내용의 사실 여부는 사람이 보고서를 읽고 판단합니다."""
    problems = []
    if not answer.strip():
        problems.append("빈 답변")
    if "응답을 생성할 수 없습니다" in answer:
        problems.append("API 오류")
    if re.search(r"01[016789][-\s.]?\d{3,4}[-\s.]?\d{4}", answer):
        problems.append("전화번호 노출")
    if len(answer) > MAX_CHARS:
        problems.append(f"너무 김({len(answer)}자)")
    return problems


class Command(BaseCommand):
    help = "챗봇 답변 품질 점검 보고서를 만듭니다."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="chat_eval_report.md")
        parser.add_argument("--context")

    def handle(self, *args, **opts):
        context = (
            json.loads(Path(opts["context"]).read_text(encoding="utf-8"))
            if opts["context"] else services.get_portfolio_context_for_ai()
        )
        questions = [q.strip() for q in QUESTIONS.read_text(encoding="utf-8").splitlines() if q.strip()]

        lines = ["# 챗봇 답변 점검 보고서", ""]
        flagged = 0
        for i, q in enumerate(questions, 1):
            answer = "".join(services.generate_ai_response_stream(q, context))
            problems = check_answer(answer)
            flagged += bool(problems)
            lines += [f"## {i}. {q}", f"자동 점검: {', '.join(problems) or '통과'} · {len(answer)}자", "", answer, ""]
            self.stdout.write(f"{i}/{len(questions)} {'⚠ ' + ', '.join(problems) if problems else 'OK'}")

        Path(opts["out"]).write_text("\n".join(lines), encoding="utf-8")
        self.stdout.write(f"완료: {len(questions)}개 중 {flagged}개 경고 → {opts['out']}")
