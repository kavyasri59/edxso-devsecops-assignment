import json
import random
import time

from celery.exceptions import Retry

from worker import celery_app
from database import SessionLocal
from models import Job, User, CreditTransaction


@celery_app.task(
    bind=True,
    max_retries=2
)
def generate_video(self, job_id, simulate_failure=False):

    # Step 1: Mark the job as running.
    db = SessionLocal()

    try:
        job = db.query(Job).filter(
            Job.id == job_id
        ).with_for_update().first()

        if job is None:
            raise ValueError(f"Job {job_id} not found")

        job.status = "running"
        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    # Step 2: Simulate video generation.
    try:
        if simulate_failure:
            raise RuntimeError("Controlled failure test")

        generation_time = random.randint(30, 90)
        time.sleep(generation_time)

        result = {
            "job_id": job_id,
            "status": "completed",
            "message": "Video generated successfully"
        }

    except Exception as exc:

        # Retry while retry attempts remain.
        if self.request.retries < self.max_retries:
            raise self.retry(
                exc=exc,
                countdown=5
            )

        # Step 3: Refund credits after final failure.
        db = SessionLocal()

        try:
            job = db.query(Job).filter(
                Job.id == job_id
            ).with_for_update().first()

            if job:
                reservation = db.query(
                    CreditTransaction
                ).filter(
                    CreditTransaction.idempotency_key
                    == f"reserve:{job_id}"
                ).with_for_update().first()

                if reservation and reservation.status == "reserved":

                    user = db.query(User).filter(
                        User.id == reservation.user_id
                    ).with_for_update().first()

                    if user:
                        refund_amount = abs(reservation.amount)

                        user.credits += refund_amount
                        reservation.status = "refunded"

                        db.add(
                            CreditTransaction(
                                user_id=user.id,
                                job_id=job_id,
                                amount=refund_amount,
                                status="completed",
                                transaction_type="refund",
                                idempotency_key=f"refund:{job_id}"
                            )
                        )

                job.status = "failed"
                job.result = json.dumps({
                    "message": "Video generation failed"
                })

                db.commit()

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

        raise

    # Step 4: Save successful result in PostgreSQL.
    db = SessionLocal()

    try:
        job = db.query(Job).filter(
            Job.id == job_id
        ).with_for_update().first()

        if job is None:
            raise ValueError(f"Job {job_id} not found")

        reservation = db.query(
            CreditTransaction
        ).filter(
            CreditTransaction.idempotency_key
            == f"reserve:{job_id}"
        ).with_for_update().first()

        job.status = "completed"
        job.result = json.dumps(result)

        if reservation and reservation.status == "reserved":
            reservation.status = "committed"

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
