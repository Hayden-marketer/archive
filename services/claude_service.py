from google import genai
import json
import os
from datetime import date

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-1.5-flash"

RECIPIENT_TEMPLATES = {
    "디자이너": """당신은 전문 업무 이메일 작성 보조 AI입니다.
디자이너에게 보내는 업무 요청 이메일을 작성하세요.

이메일 구조:
1. 인사 (수신자명 + 님)
2. 요청 배경/목적 (1-2문장)
3. 작업 요청 사항 (번호 목록)
4. 기한
5. 레퍼런스/참고 사항 (있을 경우)
6. 마무리 인사

규칙:
- 정중하고 간결하게
- 불필요한 수식어 최소화
- 업무에 집중된 내용만 포함""",

    "콘텐츠 운영자": """당신은 전문 업무 이메일 작성 보조 AI입니다.
콘텐츠 운영자에게 보내는 업무 확인/요청 이메일을 작성하세요.

이메일 구조:
1. 인사
2. 현황 확인 또는 요청 배경
3. 확인이 필요한 항목 (번호 목록)
4. 회신 요청 일정
5. 마무리 인사""",

    "기자": """당신은 전문 업무 이메일 작성 보조 AI입니다.
기자에게 보내는 기사 요청 이메일을 작성하세요.

이메일 구조:
1. 인사
2. 기사 목적 및 주요 메시지 (2-3문장)
3. 희망 일정
4. 참고 자료/키워드
5. 회신 요청
6. 마무리 인사""",

    "개발자": """당신은 전문 업무 이메일 작성 보조 AI입니다.
개발자에게 보내는 기능 요청/버그 리포트 이메일을 작성하세요.

이메일 구조:
1. 인사
2. 요청/이슈 요약 (1-2문장)
3. 상세 요구사항 또는 재현 방법 (번호 목록)
4. 우선순위 및 기한
5. 마무리 인사""",

    "기타": """당신은 전문 업무 이메일 작성 보조 AI입니다.
업무 요청 이메일을 작성하세요.

이메일 구조:
1. 인사
2. 요청 배경 및 목적
3. 요청 사항 (번호 목록)
4. 기한
5. 마무리 인사"""
}


def _parse_json(text) -> dict:
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    text = text.strip()

    # 마크다운 코드블록에서 JSON 추출
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{"):
                try:
                    return json.loads(part)
                except json.JSONDecodeError:
                    continue

    # { } 범위에서 직접 추출
    if "{" in text:
        start = text.index("{")
        end = text.rindex("}") + 1
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass

    return json.loads(text)


async def analyze_schedule(text: str) -> dict:
    today = date.today().strftime("%Y-%m-%d")
    prompt = f"""다음 텍스트에서 업무 일정을 추출하세요.

오늘 날짜: {today}

분석할 내용:
{text}

반드시 아래 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{
  "tasks": [
    {{
      "title": "업무명",
      "project_name": "프로젝트명 또는 null",
      "assignee": "담당자 또는 null",
      "start_date": "YYYY-MM-DD 또는 null",
      "end_date": "YYYY-MM-DD 또는 null",
      "deadline": "YYYY-MM-DD 또는 null",
      "priority": "HIGH 또는 MEDIUM 또는 LOW",
      "task_type": "기사작성 또는 디자인 또는 캠페인 또는 검수 또는 회의 또는 기타"
    }}
  ]
}}

규칙:
- 상대적 날짜(다음주, 내일 등)는 오늘 날짜 기준으로 절대 날짜로 변환
- 여러 업무가 있으면 모두 추출"""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    raw = response.candidates[0].content.parts[0].text
    return _parse_json(raw)


async def generate_work_request(
    content: str,
    recipient_type: str,
    recipient_name: str
) -> dict:
    system_prompt = RECIPIENT_TEMPLATES.get(recipient_type, RECIPIENT_TEMPLATES["기타"])

    prompt = f"""{system_prompt}

수신자: {recipient_name}님 ({recipient_type})

업무 내용:
{content}

반드시 아래 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{
  "subject": "이메일 제목",
  "body": "이메일 본문 (줄바꿈은 \\n 사용)"
}}"""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    raw = response.candidates[0].content.parts[0].text
    return _parse_json(raw)


async def review_content(text: str) -> dict:
    today = date.today().strftime("%Y-%m-%d")
    prompt = f"""당신은 한국어 콘텐츠 품질 검수 전문가입니다.
다음 텍스트를 검수하세요.

오늘 날짜: {today}

검수 기준:
1. 맞춤법 (국립국어원 표준국어대사전)
2. 띄어쓰기
3. 문체 일관성 (존댓말/반말 혼용)
4. 날짜-요일 정확성
5. 사회적 리스크 (차별, 혐오, 정치적 표현)
6. 광고/법률 리스크 (허위광고, 효능 보장, 과장 표현)

검수할 텍스트:
{text}

반드시 아래 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{
  "total_score": 0에서 100 사이 숫자,
  "corrected_text": "전체 수정본",
  "items": [
    {{
      "type": "SPELLING 또는 SPACING 또는 STYLE 또는 DATE_ERROR 또는 AD_RISK 또는 SOCIAL_RISK",
      "original": "원문 텍스트",
      "corrected": "수정 텍스트",
      "severity": "HIGH 또는 MEDIUM 또는 LOW",
      "description": "오류 설명"
    }}
  ],
  "social_risk_level": "SAFE 또는 CAUTION 또는 DANGER",
  "social_risk_reason": "위험 이유 또는 null"
}}"""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    raw = response.candidates[0].content.parts[0].text
    return _parse_json(raw)
