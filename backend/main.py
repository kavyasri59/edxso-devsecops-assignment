import json
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from database import SessionLocal
from models import User, Job, CreditTransaction
from tasks import generate_video
from celery.result import AsyncResult
from worker import celery_app

from prometheus_fastapi_instrumentator import Instrumentator


CREDIT_COST = 10
DEMO_USERNAME = "demo"

app = FastAPI(title="EDXSO Video Generation API")

Instrumentator().instrument(app).expose(app)


@app.on_event("startup")
def create_demo_user():
    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.username == DEMO_USERNAME
        ).first()

        if user is None:
            user = User(
                username=DEMO_USERNAME,
                credits=100
            )
            db.add(user)
            db.commit()

    finally:
        db.close()


@app.get("/")
def home():
    return {
        "message": "EDXSO API is running"
    }


@app.get("/api/credits")
def get_credits():
    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.username == DEMO_USERNAME
        ).first()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="Demo user not found"
            )

        return {
            "username": user.username,
            "credits": user.credits
        }

    finally:
        db.close()


@app.post("/api/generate")
def create_job():
    db = SessionLocal()
    job_id = str(uuid4())

    try:
        user = db.query(User).filter(
            User.username == DEMO_USERNAME
        ).with_for_update().first()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="Demo user not found"
            )

        if user.credits < CREDIT_COST:
            raise HTTPException(
                status_code=400,
                detail="Insufficient credits"
            )

        user.credits -= CREDIT_COST

        job = Job(
            id=job_id,
            user_id=user.id,
            status="queued"
        )

        db.add(job)
        db.flush()

        transaction = CreditTransaction(
            user_id=user.id,
            job_id=job_id,
            amount=-CREDIT_COST,
            status="reserved",
            transaction_type="reservation",
            idempotency_key=f"reserve:{job_id}"
        )

        db.add(transaction)
        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save job to database"
        )

    finally:
        db.close()

    try:
        generate_video.apply_async(
            args=[job_id],
            task_id=job_id
        )

    except Exception:
        refund_db = SessionLocal()

        try:
            job = refund_db.query(Job).filter(
                Job.id == job_id
            ).with_for_update().first()

            if job:
                user = refund_db.query(User).filter(
                    User.id == job.user_id
                ).with_for_update().first()

                transaction = refund_db.query(
                    CreditTransaction
                ).filter(
                    CreditTransaction.idempotency_key
                    == f"reserve:{job_id}"
                ).first()

                if user and transaction and transaction.status == "reserved":
                    user.credits += CREDIT_COST
                    transaction.status = "refunded"

                    refund_db.add(
                        CreditTransaction(
                            user_id=user.id,
                            job_id=job_id,
                            amount=CREDIT_COST,
                            status="completed",
                            transaction_type="refund",
                            idempotency_key=f"refund:{job_id}"
                        )
                    )

                job.status = "failed"
                job.result = "Task submission failed"

                refund_db.commit()

        except Exception:
            refund_db.rollback()
            raise

        finally:
            refund_db.close()

        raise HTTPException(
            status_code=503,
            detail="Could not submit video-generation task"
        )

    return {
        "job_id": job_id,
        "status": "queued",
        "credits_deducted": CREDIT_COST
    }
@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    db = SessionLocal()

    try:
        job = db.query(Job).filter(
            Job.id == job_id
        ).first()

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )

        return {
            "job_id": job.id,
            "status": job.status,
            "result": (
                json.loads(job.result)
                if job.result and job.result.startswith("{")
                else job.result
            )
        }

    finally:
        db.close()
