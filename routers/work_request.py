from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.database import get_db, WorkRequest
from services.claude_service import generate_work_request

router = APIRouter()
templates = Jinja2Templates(directory="templates")

RECIPIENT_TYPES = ["디자이너", "콘텐츠 운영자", "기자", "개발자", "기타"]


@router.get("/work-request", response_class=HTMLResponse)
async def work_request_page(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(WorkRequest).order_by(WorkRequest.created_at.desc()).limit(10))
    history = result.scalars().all()
    return templates.TemplateResponse("work_request.html", {
        "request": request,
        "recipient_types": RECIPIENT_TYPES,
        "history": history,
    })


@router.post("/work-request/generate", response_class=HTMLResponse)
async def generate(
    request: Request,
    content: str = Form(...),
    recipient_type: str = Form(...),
    recipient_name: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await generate_work_request(content, recipient_type, recipient_name)
        subject = result.get("subject", "")
        body = result.get("body", "").replace("\\n", "\n")

        # DB 저장
        wr = WorkRequest(
            recipient_type=recipient_type,
            recipient_name=recipient_name,
            subject=subject,
            body=body,
            input_content=content,
        )
        db.add(wr)
        await db.commit()

        return templates.TemplateResponse("partials/work_request_result.html", {
            "request": request,
            "subject": subject,
            "body": body,
            "recipient_name": recipient_name,
            "recipient_type": recipient_type,
        })
    except Exception as e:
        return templates.TemplateResponse("partials/work_request_error.html", {
            "request": request,
            "error": str(e),
        })


@router.get("/work-request/history", response_class=HTMLResponse)
async def history(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(WorkRequest).order_by(WorkRequest.created_at.desc()).limit(20))
    items = result.scalars().all()
    return templates.TemplateResponse("partials/work_request_history.html", {
        "request": request,
        "history": items,
    })
