import json
import random
import time

from worker import celery_app
from database import SessionLocal
from models import Job, User, CreditTransaction


@celery_app.task(bind=True, max_retries=2)
def generate_video(self, job_id, simulate_failure=False):

    # Step 1: Lock job and prevent duplicate processing.
    db = SessionLocal()

    try:
        job = db.query(Job).filter(
            Job.id == job_id
        ).with_for_update().first()

        if job is None:
            raise ValueError(f"Job {job_id} not found")

        if job.status in ("completed", "failed"):
            return {
                "job_id": job_id,
                "status": job.status,
                "message": "Job already finalized; duplicate execution skipped"
            }

        if job.status == "running":
            return {
                "job_id": job_id,
                "status": "running",
                "message": "Duplicate execution skipped"
            }

        if job.status != "queued":
            return {
                "job_id": job_id,
                "status": job.status,
                "message": "Job is not eligible for processing"
            }

        job.status = "running"
        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    # Step 2: Simulate generation.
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

        # Reset to queued before retry so the next attempt can run.
        if self.request.retries < self.max_retries:
            retry_db = SessionLocal()

            try:
                job = retry_db.query(Job).filter(
                    Job.id == job_id
                ).with_for_update().first()

                if job and job.status == "running":
                    job.status = "queued"
                    retry_db.commit()

            except Exception:
                retry_db.rollback()
                raise

            finally:
                retry_db.close()

            raise self.retry(exc=exc, countdown=5)

        # Step 3: Final failure - refund once.
        refund_db = SessionLocal()

        try:
            job = refund_db.query(Job).filter(
                Job.id == job_id
            ).with_for_update().first()

            if job and job.status not in ("completed", "failed"):
                reservation = refund_db.query(
                    CreditTransaction
                ).filter(
                    CreditTransaction.idempotency_key
                    == f"reserve:{job_id}"
                ).with_for_update().first()

                if reservation and reservation.status == "reserved":
                    user = refund_db.query(User).filter(
                        User.id == reservation.user_id
                    ).with_for_update().first()

                    if user:
                        refund_amount = abs(reservation.amount)

                        user.credits += refund_amount
                        reservation.status = "refunded"

                        refund_db.add(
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

                refund_db.commit()

        except Exception:
            refund_db.rollback()
            raise

        finally:
            refund_db.close()

        raise

    # Step 4: Commit successful generation.
    db = SessionLocal()

    try:
        job = db.query(Job).filter(
            Job.id == job_id
        ).with_for_update().first()

        if job is None:
            raise ValueError(f"Job {job_id} not found")

        if job.status in ("completed", "failed"):
            return {
                "job_id": job_id,
                "status": job.status,
                "message": "Job was finalized before result commit"
            }

        reservation = db.query(
            CreditTransaction
        ).filter(
            CreditTransaction.idempotency_key
            == f"reserve:{job_id}"
        ).with_for_update().first()

        if reservation is None or reservation.status != "reserved":
            job.status = "failed"
            job.result = json.dumps({
                "message": "Credit reservation missing or already finalized"
            })
            db.commit()

            raise ValueError("Cannot complete job without an active credit reservation")

        job.status = "completed"
        job.result = json.dumps(result)
        reservation.status = "committed"

        db.commit()
        return result

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
