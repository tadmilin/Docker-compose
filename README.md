# Task Manager — Docker Compose Demo

โปรเจกต์นี้ทำขึ้นเพื่อลอง Docker Compose ครับ เป็น Task Manager ธรรมดาๆ แต่ใช้หลาย container ทำงานร่วมกัน

## มีอะไรบ้าง

- **FastAPI** — backend ตัว API (Python)
- **PostgreSQL** — เก็บข้อมูล task
- **Redis** — cache รายการ task ไว้ 30 วิ ไม่ต้องไปดึง DB ทุกครั้ง
- **Nginx** — serve หน้าเว็บ + ทำ reverse proxy ให้ `/api/` ไปที่ FastAPI

## รันยังไง

ต้องมี Docker ก่อนนะครับ แล้วก็

```bash
docker compose up --build -d
```

แค่นั้นเลย เปิด browser ไปที่ `http://localhost:8080` ได้เลย

## โครงสร้างไฟล์

```
taskmanager/
├── docker-compose.yml
├── api/
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    └── html/
        └── index.html
```

## API endpoints

| Method | Path | ทำอะไร |
|--------|------|---------|
| GET | `/api/tasks` | ดึงรายการ task ทั้งหมด |
| POST | `/api/tasks` | เพิ่ม task ใหม่ |
| PUT | `/api/tasks/{id}` | แก้ไข task |
| DELETE | `/api/tasks/{id}` | ลบ task |

## หยุด

```bash
docker compose down
```

ถ้าอยากลบ volume (ข้อมูลใน DB) ด้วย ก็เพิ่ม `-v` ต่อท้าย
