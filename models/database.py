from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, String, Integer, Text, DateTime, text
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./ec21.db")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    project_name = Column(String(200))
    assignee = Column(String(100))
    start_date = Column(String(20))
    end_date = Column(String(20))
    deadline = Column(String(20))
    priority = Column(String(20), default="MEDIUM")  # HIGH, MEDIUM, LOW
    task_type = Column(String(50))
    status = Column(String(20), default="TODO")      # TODO, IN_PROGRESS, DONE
    client = Column(String(50))                       # 클라이언트
    source_text = Column(Text)
    google_event_id = Column(String(255))             # Google Calendar 이벤트 ID
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class ContentReview(Base):
    __tablename__ = "content_reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    original_text = Column(Text)
    corrected_text = Column(Text)
    total_score = Column(Integer)
    items_json = Column(Text)          # JSON 직렬화된 검수 항목
    social_risk_level = Column(String(10))
    created_at = Column(DateTime, default=datetime.now)


class WorkRequest(Base):
    __tablename__ = "work_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipient_type = Column(String(30))
    recipient_name = Column(String(100))
    subject = Column(String(500))
    body = Column(Text)
    input_content = Column(Text)
    created_at = Column(DateTime, default=datetime.now)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # 기존 DB에 신규 컬럼 추가 (없으면 추가)
        for col, typedef in [
            ("client", "VARCHAR(50)"),
            ("google_event_id", "VARCHAR(255)"),
        ]:
            try:
                await conn.execute(text(f"ALTER TABLE tasks ADD COLUMN {col} {typedef}"))
            except Exception:
                pass
