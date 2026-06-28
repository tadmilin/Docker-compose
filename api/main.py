import json
import os

import asyncpg
import redis.asyncio as aioredis
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Task Manager API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://taskuser:taskpass@db:5432/taskdb")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
CACHE_TTL = 30  # seconds


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    done: bool = False


@app.on_event("startup")
async def startup():
    app.state.db = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    app.state.redis = aioredis.from_url(REDIS_URL, decode_responses=True)

    async with app.state.db.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id        SERIAL PRIMARY KEY,
                title     TEXT NOT NULL,
                description TEXT DEFAULT '',
                done      BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)


@app.on_event("shutdown")
async def shutdown():
    await app.state.db.close()
    await app.state.redis.aclose()


def row_to_dict(row):
    d = dict(row)
    d["created_at"] = d["created_at"].isoformat()
    return d


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "task-api"}


@app.get("/api/tasks")
async def list_tasks():
    cached = await app.state.redis.get("tasks:all")
    if cached:
        return {"data": json.loads(cached), "source": "cache"}

    async with app.state.db.acquire() as conn:
        rows = await conn.fetch("SELECT * FROM tasks ORDER BY created_at DESC")
        tasks = [row_to_dict(r) for r in rows]

    await app.state.redis.setex("tasks:all", CACHE_TTL, json.dumps(tasks))
    return {"data": tasks, "source": "db"}


@app.post("/api/tasks", status_code=201)
async def create_task(task: TaskCreate):
    async with app.state.db.acquire() as conn:
        row = await conn.fetchrow(
            "INSERT INTO tasks (title, description, done) VALUES ($1, $2, $3) RETURNING *",
            task.title, task.description, task.done,
        )
    await app.state.redis.delete("tasks:all")
    return row_to_dict(row)


@app.put("/api/tasks/{task_id}")
async def update_task(task_id: int, task: TaskCreate):
    async with app.state.db.acquire() as conn:
        row = await conn.fetchrow(
            "UPDATE tasks SET title=$1, description=$2, done=$3 WHERE id=$4 RETURNING *",
            task.title, task.description, task.done, task_id,
        )
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    await app.state.redis.delete("tasks:all")
    return row_to_dict(row)


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int):
    async with app.state.db.acquire() as conn:
        row = await conn.fetchrow("DELETE FROM tasks WHERE id=$1 RETURNING id", task_id)
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    await app.state.redis.delete("tasks:all")
    return {"deleted": task_id}
