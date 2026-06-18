import calendar as cal
from datetime import date, timedelta
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.database import get_db, Task
from config import CLIENTS, CLIENT_DOT_COLORS, CLIENT_BADGE_COLORS

router = APIRouter()
templates = Jinja2Templates(directory="templates")

MONTH_NAMES = ["", "1월", "2월", "3월", "4월", "5월",
               "6월", "7월", "8월", "9월", "10월", "11월", "12월"]


@router.get("/calendar-view", response_class=HTMLResponse)
async def calendar_page(
    request: Request,
    year: int = None,
    month: int = None,
    client_filter: str = "",
    db: AsyncSession = Depends(get_db),
):
    today = date.today()
    y = year or today.year
    m = month or today.month

    first_day = date(y, m, 1)
    last_day = date(y, m, cal.monthrange(y, m)[1])

    prev_y, prev_m = (y - 1, 12) if m == 1 else (y, m - 1)
    next_y, next_m = (y + 1, 1) if m == 12 else (y, m + 1)

    # 이번 달 + 전후 여유분 조회 (캘린더 그리드가 6주까지 뻗을 수 있음)
    grid_start = first_day - timedelta(days=first_day.weekday())  # 월요일 기준
    grid_end = last_day + timedelta(days=(6 - last_day.weekday()))

    query = select(Task).where(
        Task.deadline >= grid_start.isoformat(),
        Task.deadline <= grid_end.isoformat(),
        Task.status != "DONE",
    )
    if client_filter:
        query = query.where(Task.client == client_filter)

    result = await db.execute(query.order_by(Task.deadline))
    tasks = result.scalars().all()

    # 날짜별 그룹핑
    task_map: dict[str, list] = {}
    for task in tasks:
        if task.deadline:
            task_map.setdefault(task.deadline, []).append(task)

    # 달력 주 생성 (월요일 시작)
    weeks = []
    cursor = grid_start
    while cursor <= grid_end:
        week = []
        for _ in range(7):
            week.append(cursor)
            cursor += timedelta(days=1)
        weeks.append(week)
        if cursor > grid_end and len(weeks) >= 4:
            break

    # 이번 달 전체 업무 요약
    all_month = await db.execute(
        select(Task).where(
            Task.deadline >= first_day.isoformat(),
            Task.deadline <= last_day.isoformat(),
        )
    )
    month_tasks = all_month.scalars().all()

    client_counts: dict[str, int] = {}
    for t in month_tasks:
        c = t.client or "미지정"
        client_counts[c] = client_counts.get(c, 0) + 1

    return templates.TemplateResponse("calendar.html", {
        "request": request,
        "year": y,
        "month": m,
        "month_name": MONTH_NAMES[m],
        "today": today.isoformat(),
        "today_obj": today,
        "first_day": first_day,
        "weeks": weeks,
        "task_map": task_map,
        "prev_y": prev_y, "prev_m": prev_m,
        "next_y": next_y, "next_m": next_m,
        "clients": CLIENTS,
        "client_filter": client_filter,
        "client_dot_colors": CLIENT_DOT_COLORS,
        "client_badge_colors": CLIENT_BADGE_COLORS,
        "client_counts": client_counts,
        "total_month_tasks": len(month_tasks),
    })
