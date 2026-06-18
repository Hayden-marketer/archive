from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from models.database import get_db, Task, ContentReview, WorkRequest
from datetime import date, timedelta

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: AsyncSession = Depends(get_db)):
    today = date.today().isoformat()
    week_end = (date.today() + timedelta(days=7)).isoformat()

    # 오늘의 일정
    today_result = await db.execute(
        select(Task).where(Task.deadline == today, Task.status != "DONE")
    )
    today_tasks = today_result.scalars().all()

    # 금주 마감 업무 (오늘~7일)
    week_result = await db.execute(
        select(Task)
        .where(Task.deadline >= today, Task.deadline <= week_end, Task.status != "DONE")
        .order_by(Task.deadline.asc())
        .limit(5)
    )
    week_tasks = week_result.scalars().all()

    # 진행중 업무
    progress_result = await db.execute(
        select(Task).where(Task.status == "IN_PROGRESS").limit(5)
    )
    progress_tasks = progress_result.scalars().all()

    # 최근 검수
    review_result = await db.execute(
        select(ContentReview).order_by(ContentReview.created_at.desc()).limit(3)
    )
    recent_reviews = review_result.scalars().all()

    # 최근 요청서
    wr_result = await db.execute(
        select(WorkRequest).order_by(WorkRequest.created_at.desc()).limit(3)
    )
    recent_requests = wr_result.scalars().all()

    # 통계
    total_result = await db.execute(select(func.count(Task.id)))
    total_tasks = total_result.scalar()

    done_result = await db.execute(select(func.count(Task.id)).where(Task.status == "DONE"))
    done_tasks = done_result.scalar()

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "today": today,
        "today_tasks": today_tasks,
        "week_tasks": week_tasks,
        "progress_tasks": progress_tasks,
        "recent_reviews": recent_reviews,
        "recent_requests": recent_requests,
        "total_tasks": total_tasks,
        "done_tasks": done_tasks,
    })
