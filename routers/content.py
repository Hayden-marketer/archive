from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.database import get_db, ContentReview
from services.claude_service import review_content
import json

router = APIRouter()
templates = Jinja2Templates(directory="templates")

TYPE_LABELS = {
    "SPELLING": "오탈자",
    "SPACING": "띄어쓰기",
    "STYLE": "문체",
    "DATE_ERROR": "날짜오류",
    "AD_RISK": "광고리스크",
    "SOCIAL_RISK": "사회적리스크",
}
SEVERITY_LABELS = {"HIGH": "높음", "MEDIUM": "보통", "LOW": "낮음"}
RISK_LABELS = {"SAFE": "안전", "CAUTION": "주의", "DANGER": "위험"}


@router.get("/content", response_class=HTMLResponse)
async def content_page(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ContentReview).order_by(ContentReview.created_at.desc()).limit(10)
    )
    history = result.scalars().all()
    return templates.TemplateResponse("content.html", {
        "request": request,
        "history": history,
        "risk_labels": RISK_LABELS,
    })


@router.post("/content/review", response_class=HTMLResponse)
async def review(
    request: Request,
    text: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await review_content(text)

        items = result.get("items", [])
        counts = {}
        for item in items:
            t = item.get("type", "기타")
            counts[t] = counts.get(t, 0) + 1

        review_obj = ContentReview(
            original_text=text,
            corrected_text=result.get("corrected_text", text),
            total_score=result.get("total_score", 100),
            items_json=json.dumps(items, ensure_ascii=False),
            social_risk_level=result.get("social_risk_level", "SAFE"),
        )
        db.add(review_obj)
        await db.commit()
        await db.refresh(review_obj)

        return templates.TemplateResponse("partials/content_result.html", {
            "request": request,
            "review": review_obj,
            "items": items,
            "counts": counts,
            "type_labels": TYPE_LABELS,
            "severity_labels": SEVERITY_LABELS,
            "risk_labels": RISK_LABELS,
            "social_risk_reason": result.get("social_risk_reason"),
        })
    except Exception as e:
        return templates.TemplateResponse("partials/content_error.html", {
            "request": request,
            "error": str(e),
        })


@router.get("/content/review/{review_id}", response_class=HTMLResponse)
async def review_detail(review_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    review_obj = await db.get(ContentReview, review_id)
    if not review_obj:
        return HTMLResponse("검수 결과를 찾을 수 없습니다.", status_code=404)
    items = json.loads(review_obj.items_json or "[]")
    counts = {}
    for item in items:
        t = item.get("type", "기타")
        counts[t] = counts.get(t, 0) + 1
    return templates.TemplateResponse("partials/content_result.html", {
        "request": request,
        "review": review_obj,
        "items": items,
        "counts": counts,
        "type_labels": TYPE_LABELS,
        "severity_labels": SEVERITY_LABELS,
        "risk_labels": RISK_LABELS,
        "social_risk_reason": None,
    })
