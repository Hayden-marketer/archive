from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
from models.database import init_db
from seed_data import seed
from routers import dashboard, schedule, work_request, content
from routers import calendar_view
import json

load_dotenv()

app = FastAPI(title="EC21 업무관리 플랫폼", docs_url=None, redoc_url=None)

# Jinja2 tojson 필터 전역 등록
from jinja2 import Environment
def _tojson(value):
    return json.dumps(value, ensure_ascii=False)

app.mount("/static", StaticFiles(directory="static"), name="static")

# tojson 필터를 모든 라우터의 Jinja2 환경에 등록
from routers import dashboard as _d, schedule as _s, work_request as _w, content as _c
for _mod in [_d, _s, _w, _c, calendar_view]:
    if hasattr(_mod, 'templates'):
        _mod.templates.env.filters['tojson'] = _tojson

app.include_router(dashboard.router)
app.include_router(schedule.router)
app.include_router(work_request.router)
app.include_router(content.router)
app.include_router(calendar_view.router)


@app.on_event("startup")
async def startup():
    await init_db()
    await seed()
