import argparse
from datetime import datetime, timedelta, timezone

from database import SessionLocal
from models import Job, User, CreditTransaction


def reconcile(older_than_minutes=10, apply=False, job_id=None):
    cutoff = datetime.now(timezone.utc) - timedelta(
        minutes=older_than_minutes
    )

    db = SessionLocal()

    try:
        query = db.query(Job).filter(
            Job.status.in_(["queued", "running"]),
            Job.updated_at < cutoff
        )

        if job_id:
            query = query.filter(Job.id == job_id)

        candidates = (
            query
            .order_by(Job.updated_at.asc())
            .all()
        )

        print(f"Stale jobs found: {len(candidates)}")
        print(f"Stale threshold: {older_than_minutes} minutes")
        print(f"Mode: {'APPLY' if apply else 'DRY RUN'}")

        for candidate in candidates:
            print(
                f"\nJob: {candidate.id} | "
                f"Status: {candidate.status} | "
                f"Last update: {candidate.updated_at}"
            )

            if not apply:
                continue

            job = (
                db.query(Job)
                .filter(Job.id == candidate.id)
                .with_for_update()
                .first()
            )

            if not job or job.status not in ("queued", "running"):
                db.rollback()
                print("Skipped: job state changed.")
                continue

            last_update = job.updated_at or job.created_at

            if last_update and last_update >= cutoff:
                db.rollback()
                print("Skipped: job is no longer stale.")
                continue

            reservation = (
                db.query(CreditTransaction)
                .filter(
                    CreditTransaction.idempotency_key
                    == f"reserve:{job.id}"
                )
                .with_for_update()
                .first()
            )

            if reservation and reservation.status == "reserved":
                refund_key = f"refund:{job.id}"

                existing_refund = (
                    db.query(CreditTransaction)
                    .filter(
                        CreditTransaction.idempotency_key == refund_key
                    )
                    .first()
                )

                if not existing_refund:
                    user = (
                        db.query(User)
                        .filter(User.id == reservation.user_id)
                        .with_for_update()
                        .first()
                    )

                    if user:
                        refund_amount = abs(reservation.amount)
                        user.credits += refund_amount

                        db.add(
                            CreditTransaction(
                                user_id=user.id,
                                job_id=job.id,
                                amount=refund_amount,
                                status="completed",
                                transaction_type="refund",
                                idempotency_key=refund_key
                            )
                        )

                reservation.status = "refunded"

            job.status = "failed"
            job.result = (
                '{"message":"Job marked failed by stale-job reconciliation"}'
            )

            db.commit()
            print("Reconciled: job failed; reservation checked.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Find and reconcile abandoned generation jobs."
    )
    parser.add_argument(
        "--older-than-minutes",
        type=int,
        default=10
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply reconciliation. Default is dry-run."
    )

    parser.add_argument(
        "--job-id",
        type=str,
        help="Reconcile only this specific job ID."
    )

    args = parser.parse_args()

    if args.older_than_minutes < 1:
        parser.error("--older-than-minutes must be at least 1")

    reconcile(args.older_than_minutes, args.apply, args.job_id)
