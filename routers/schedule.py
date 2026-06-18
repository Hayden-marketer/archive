from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from models.database import get_db, Task
from services.claude_service import analyze_schedule
from config import CLIENTS, CLIENT_BADGE_COLORS
from datetime import datetime, date, timedelta
from urllib.parse import quote

router = APIRouter()
templates = Jinja2Templates(directory="templates")

PRIORITY_LABELS = {"HIGH": "높음", "MEDIUM": "중간", "LOW": "낮음"}
STATUS_LABELS = {"TODO": "예정", "IN_PROGRESS": "진행중", "DONE": "완료"}


def make_gcal_link(task: Task) -> str:
    title = quote(task.title)
    details_parts = []
    if task.client:
        details_parts.append(f"클라이언트: {task.client}")
    if task.project_name:
        details_parts.append(f"프로젝트: {task.project_name}")
    if task.assignee:
        details_parts.append(f"담당자: {task.assignee}")
    details = quote("\n".join(details_parts))

    if task.deadline:
        d = task.deadline.replace("-", "")
        next_d = (date.fromisoformat(task.deadline) + timedelta(days=1)).strftime("%Y%m%d")
        dates = f"{d}/{next_d}"
    else:
        dates = ""

    return (
        f"https://calendar.google.com/calendar/render"
        f"?action=TEMPLATE&text={title}&dates={dates}&details={details}"
    )


@router.get("/schedule", response_class=HTMLResponse)
async def schedule_page(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).order_by(Task.deadline.asc().nullslast()))
    tasks = result.scalars().all()
    return templates.TemplateResponse("schedule.html", {
        "request": request,
        "tasks": tasks,
        "priority_labels": PRIORITY_LABELS,
        "status_labels": STATUS_LABELS,
        "clients": CLIENTS,
        "client_badge_colors": CLIENT_BADGE_COLORS,
        "make_gcal_link": make_gcal_link,
    })


@router.post("/schedule/analyze", response_class=HTMLResponse)
async def analyze(request: Request, text: str = Form(...),
                  client: str = Form(""), db: AsyncSession = Depends(get_db)):
    try:
        result = await analyze_schedule(text)
        extracted = result.get("tasks", [])
    except Exception as e:
        return templates.TemplateResponse("partials/analyze_error.html", {
            "request": request, "error": str(e)
        })
    return templates.TemplateResponse("partials/analyze_result.html", {
        "request": request,
        "tasks": extracted,
        "source_text": text,
        "selected_client": client,
        "clients": CLIENTS,
    })


@router.post("/schedule/save", response_class=HTMLResponse)
async def save_tasks(request: Request, db: AsyncSession = Depends(get_db)):
    form = await request.form()
    titles = form.getlist("title")
    deadlines = form.getlist("deadline")
    priorities = form.getlist("priority")
    task_types = form.getlist("task_type")
    source_text = form.get("source_text", "")
    client = form.get("client", "")

    saved = []
    for i, title in enumerate(titles):
        if not title.strip():
            continue
        task = Task(
            title=title,
            deadline=deadlines[i] if i < len(deadlines) else None,
            priority=priorities[i] if i < len(priorities) else "MEDIUM",
            task_type=task_types[i] if i < len(task_types) else "기타",
            client=client or None,
            source_text=source_text,
        )
        db.add(task)
        saved.append(task)
    await db.commit()

    result = await db.execute(select(Task).order_by(Task.deadline.asc().nullslast()))
    tasks = result.scalars().all()
    return templates.TemplateResponse("partials/task_list.html", {
        "request": request,
        "tasks": tasks,
        "priority_labels": PRIORITY_LABELS,
        "status_labels": STATUS_LABELS,
        "client_badge_colors": CLIENT_BADGE_COLORS,
        "make_gcal_link": make_gcal_link,
    })


@router.post("/schedule/task/add", response_class=HTMLResponse)
async def add_task(
    request: Request,
    title: str = Form(...),
    deadline: str = Form(None),
    priority: str = Form("MEDIUM"),
    task_type: str = Form("기타"),
    project_name: str = Form(None),
    assignee: str = Form(None),
    client: str = Form(None),
    db: AsyncSession = Depends(get_db),
):
    task = Task(
        title=title,
        deadline=deadline or None,
        priority=priority,
        task_type=task_type,
        project_name=project_name or None,
        assignee=assignee or None,
        client=client or None,
    )
    db.add(task)
    await db.commit()

    result = await db.execute(select(Task).order_by(Task.deadline.asc().nullslast()))
    tasks = result.scalars().all()
    return templates.TemplateResponse("partials/task_list.html", {
        "request": request,
        "tasks": tasks,
        "priority_labels": PRIORITY_LABELS,
        "status_labels": STATUS_LABELS,
        "client_badge_colors": CLIENT_BADGE_COLORS,
        "make_gcal_link": make_gcal_link,
    })


@router.post("/schedule/task/{task_id}/status", response_class=HTMLResponse)
async def update_status(
    task_id: int,
    request: Request,
    status: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(Task).where(Task.id == task_id).values(status=status, updated_at=datetime.now())
    )
    await db.commit()

    result = await db.execute(select(Task).order_by(Task.deadline.asc().nullslast()))
    tasks = result.scalars().all()
    return templates.TemplateResponse("partials/task_list.html", {
        "request": request,
        "tasks": tasks,
        "priority_labels": PRIORITY_LABELS,
        "status_labels": STATUS_LABELS,
        "client_badge_colors": CLIENT_BADGE_COLORS,
        "make_gcal_link": make_gcal_link,
    })


@router.delete("/schedule/task/{task_id}", response_class=HTMLResponse)
async def delete_task(task_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    await db.execute(delete(Task).where(Task.id == task_id))
    await db.commit()

    result = await db.execute(select(Task).order_by(Task.deadline.asc().nullslast()))
    tasks = result.scalars().all()
    return templates.TemplateResponse("partials/task_list.html", {
        "request": request,
        "tasks": tasks,
        "priority_labels": PRIORITY_LABELS,
        "status_labels": STATUS_LABELS,
        "client_badge_colors": CLIENT_BADGE_COLORS,
        "make_gcal_link": make_gcal_link,
    })
