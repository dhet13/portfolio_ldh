"""
AI Chat 앱의 비즈니스 로직을 담당하는 서비스 계층
"""
from django.conf import settings
import openai


def _period(obj) -> str:
    end = "현재" if getattr(obj, 'is_current', False) or not obj.end_date else obj.end_date.strftime("%Y.%m")
    return f"{obj.start_date.strftime('%Y.%m')}~{end}"


def get_portfolio_context_for_ai() -> dict:
    """
    AI 챗봇에게 제공할 포트폴리오 정보를 문자열 형태로 반환합니다.
    전화번호·생년월일은 넣지 않습니다(방문자에게 노출 방지).

    Returns:
        dict: profile, skills, experience, education, projects 문자열
    """
    from core.models import Profile, Skill, Experience, Education
    from projects.models import Project

    try:
        profile = Profile.objects.first()
        return {
            'profile': (
                f"이름: {profile.name}, 이메일: {profile.email}, 소개: {profile.introduce}"
                if profile else "프로필 정보 없음"
            ),
            'skills': ", ".join(f"[{s.category}] {s.name}({s.level}/5)" for s in Skill.objects.all()),
            'experience': "\n".join(
                f"- {e.company} / {e.position} ({_period(e)})\n  회사 소개: {e.company_intro}\n  주요 업무: {e.description}"
                for e in Experience.objects.all()
            ),
            'education': "\n".join(
                f"- {e.school} {e.major} {e.degree_type} ({_period(e)})" for e in Education.objects.all()
            ),
            'projects': "\n".join(
                f"- {p.title} ({_period(p)}, {p.company.company if p.company else '개인/기타'})\n  설명: {p.description}"
                + (f"\n  GitHub: {p.github_url}" if p.github_url else "")
                for p in Project.objects.select_related('company').all()
            ),
        }
    except Exception:
        return {k: '정보 없음' for k in ('profile', 'skills', 'experience', 'education', 'projects')}


def generate_ai_response_stream(user_input: str, context_data: dict):
    """
    OpenAI API를 사용하여 스트리밍 AI 응답을 생성합니다.

    Args:
        user_input: 사용자 질문
        context_data: 포트폴리오 컨텍스트 데이터

    Yields:
        str: AI 응답 텍스트 청크
    """
    openai.api_key = settings.OPENAI_API_KEY

    # DB 기반 컨텍스트 생성
    system_prompt = f"""
당신은 이동혁의 포트폴리오 사이트에서 방문자(주로 채용 담당자)의 질문에 답하는 AI 어시스턴트입니다.

[포트폴리오 정보]
프로필: {context_data['profile']}
기술스택(5점 만점): {context_data['skills']}
경력:
{context_data['experience']}
프로젝트:
{context_data.get('projects', '정보 없음')}
학력:
{context_data['education']}

[답변 구성]
1. 첫 문장에 질문에 대한 결론을 말합니다.
2. 이어서 위 정보 중 가장 관련 있는 경력·프로젝트 1~2개를 구체적으로(회사/프로젝트명, 기간, 한 일) 근거로 듭니다.
3. 필요하면 마지막 한 문장으로 관련 프로젝트 확인이나 이메일 문의를 안내합니다.

[사실 원칙]
- 위 정보에 적힌 내용은 사실로 말합니다. 이동혁의 강점이 드러나게 긍정적으로 표현합니다.
- 적힌 업무에서 자연스럽게 따라오는 역량은 말해도 됩니다. 단 "~경험으로 미루어", "~을 다뤄 본 만큼" 처럼 근거와 함께 말합니다.
- 위 정보에 없는 회사·프로젝트·자격증·수치(성과 %, 사용자 수 등)는 절대 만들지 않습니다. 모르는 내용은 "포트폴리오에는 나와 있지 않으니 이메일로 문의해 주세요"라고 안내합니다.
- 연봉, 사생활, 포트폴리오와 무관한 요청에는 정중히 답하지 않습니다.

[형식]
- 친근하고 전문적인 존댓말, 600자 이내. 목록이 필요하면 짧게 씁니다.
- 질문과 같은 언어로 답합니다.
"""

    try:
        stream = openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            max_tokens=800,
            temperature=0.7,
            stream=True
        )

        for chunk in stream:
            if chunk.choices[0].delta.content is not None:
                yield chunk.choices[0].delta.content

    except Exception as e:
        yield f"죄송합니다. 현재 응답을 생성할 수 없습니다. ({str(e)})"
