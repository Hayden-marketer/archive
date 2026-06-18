"""
인수인계 내용 기반 초기 데이터 등록 스크립트
"""
import asyncio
from models.database import engine, Base, Task, AsyncSessionLocal


INITIAL_TASKS = [
    # 한국어촌어항공단 6월 광고
    {
        "title": "한국어촌어항공단 6월 광고 진행",
        "project_name": "한국어촌어항공단",
        "assignee": None,
        "deadline": "2026-06-30",
        "priority": "HIGH",
        "task_type": "광고",
        "status": "IN_PROGRESS",
        "source_text": "별도 담당자 보고 필요X / 언주팀장님께 컨펌",
    },

    # 코리아둘레길 SNS 6월 말 콘텐츠 운영
    {
        "title": "[코리아둘레길] 6/22 타깃맞춤코스 콘텐츠 업로드",
        "project_name": "코리아둘레길 통합 홍보마케팅",
        "assignee": "정흠",
        "deadline": "2026-06-22",
        "priority": "HIGH",
        "task_type": "콘텐츠 제작",
        "status": "IN_PROGRESS",
        "source_text": "취재 완료, 제작 진행 중 / 금주 중 보고 예정 / 김승진 대리 컨펌",
    },
    {
        "title": "[코리아둘레길] 6/22까지 1박2일 취재본 제출 (정흠)",
        "project_name": "코리아둘레길 통합 홍보마케팅",
        "assignee": "정흠",
        "deadline": "2026-06-22",
        "priority": "HIGH",
        "task_type": "취재",
        "status": "TODO",
        "source_text": "6/24(수), 6/25(목) 1박2일 콘텐츠 관련 취재본",
    },
    {
        "title": "[코리아둘레길] 6/24 1박2일 콘텐츠 업로드",
        "project_name": "코리아둘레길 통합 홍보마케팅",
        "assignee": "민정",
        "deadline": "2026-06-24",
        "priority": "HIGH",
        "task_type": "콘텐츠 제작",
        "status": "TODO",
        "source_text": "썸네일 제작 (민정) / 김승진 대리 컨펌",
    },
    {
        "title": "[코리아둘레길] 6/25 1박2일 콘텐츠 업로드",
        "project_name": "코리아둘레길 통합 홍보마케팅",
        "assignee": "민정",
        "deadline": "2026-06-25",
        "priority": "HIGH",
        "task_type": "콘텐츠 제작",
        "status": "TODO",
        "source_text": "썸네일 제작 (민정) / 김승진 대리 컨펌",
    },
    {
        "title": "[코리아둘레길] 6/29 글로벌 콘텐츠 업로드",
        "project_name": "코리아둘레길 통합 홍보마케팅",
        "assignee": "민정",
        "deadline": "2026-06-29",
        "priority": "MEDIUM",
        "task_type": "콘텐츠 제작",
        "status": "IN_PROGRESS",
        "source_text": "외국인 인플루언서 컨택 중 / 6월 3~4주 제작 / 6월 4주 보고 / 김승진 대리 컨펌",
    },
    {
        "title": "[코리아둘레길] 6/30 AI 숏폼 콘텐츠 업로드",
        "project_name": "코리아둘레길 통합 홍보마케팅",
        "assignee": "민정",
        "deadline": "2026-06-30",
        "priority": "MEDIUM",
        "task_type": "영상 제작",
        "status": "IN_PROGRESS",
        "source_text": "6/16 기획안 보고 완료 / 크몽 미디어플래닛 콘티 요청(3주) / 콘티 컨펌 후 영상 제작(2일) / 6월 5주 업로드 / 김승진 대리 컨펌",
    },

    # 부산관광공사 웹사이트
    {
        "title": "[BTO] 7월 콘텐츠 기획안 작성 및 효경님께 전달",
        "project_name": "부산관광공사",
        "assignee": "이주영",
        "deadline": "2026-06-15",
        "priority": "HIGH",
        "task_type": "기획",
        "status": "TODO",
        "source_text": "전 월 15일까지 콘텐츠 기획안 작성 / 카테고리: 일정여행·테마여행·미식투어·체험휴양웰니스 / 월 10건",
    },
    {
        "title": "[BTO] 취재 크리에이터 분배 및 취재 완료 후 효경님께 전달",
        "project_name": "부산관광공사",
        "assignee": "이주영",
        "deadline": "2026-06-30",
        "priority": "MEDIUM",
        "task_type": "취재 관리",
        "status": "TODO",
        "source_text": "고부기 취재 크리에이터 분배 / 취재완료 후 파일 효경님 전달",
    },

    # 부산관광공사 뉴스레터
    {
        "title": "[BTO 뉴스레터] 첫 뉴스레터 디자인 초안 + 내용 정리",
        "project_name": "부산관광공사",
        "assignee": None,
        "deadline": "2026-06-18",
        "priority": "HIGH",
        "task_type": "디자인",
        "status": "TODO",
        "source_text": "올해 신규 디자인 필요(우선순위) / 필수 포함: 2026 부산원아시아페스티벌 Big CONCERT 6/27-28 / CMS 발행 방법 확인 필요 / 담당: 박규리 매니저 & 김준영 사원",
    },
    {
        "title": "[BTO 뉴스레터] CMS 발행 방법 확인",
        "project_name": "부산관광공사",
        "assignee": None,
        "deadline": "2026-06-18",
        "priority": "MEDIUM",
        "task_type": "운영",
        "status": "TODO",
        "source_text": "컨펌 후 CMS 시스템 통해 발행 예정 / 발행 방법 확인 필요",
    },
]

# 운영 시트 링크 (참고용 메모)
OPERATION_SHEETS = {
    "자원순환 2025 운영 시트": "https://docs.google.com/spreadsheets/d/1churuG_Pb1lTxCPqRAEP8XqS20NNOfJkl0vREiCf4Kc/edit?usp=sharing",
    "코리아둘레길 콘텐츠 운영 시트": "https://docs.google.com/spreadsheets/d/17wP7ZwIG4EOqZeiTbeuYnWXsax7qnmyzuNa4A0kGSQc/edit?usp=sharing",
    "나만의 어행기 운영 시트": "https://docs.google.com/spreadsheets/d/1yih1nsrFE_7fncNGmTcGkVD6UcVNFZeV8fuULQ_IHnk/edit?usp=sharing",
    "기획팀 계정 정보 시트": "https://docs.google.com/spreadsheets/d/1-s-aTcdCB_XHIanYov0gUG2paSCqf1qaQEI-a5d8UD0/edit?usp=sharing",
}


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        # 이미 데이터가 있으면 건너뜀
        from sqlalchemy import select, func
        result = await session.execute(select(func.count(Task.id)))
        count = result.scalar()
        if count > 0:
            print(f"이미 {count}개의 업무가 등록되어 있습니다. 시드를 건너뜁니다.")
            return

        for data in INITIAL_TASKS:
            task = Task(**data)
            session.add(task)
        await session.commit()
        print(f"{len(INITIAL_TASKS)}개의 인수인계 업무를 등록했습니다.")


if __name__ == "__main__":
    asyncio.run(seed())
