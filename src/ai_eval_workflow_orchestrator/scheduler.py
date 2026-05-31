import json
from datetime import UTC, datetime

from sqlmodel import Session, select

from ai_eval_workflow_orchestrator.models import WorkflowJob


def create_job(
    session: Session,
    job_name: str,
    job_type: str,
    payload: dict[str, object] | None = None,
    max_retries: int = 1,
) -> WorkflowJob:
    job = WorkflowJob(
        job_name=job_name,
        job_type=job_type,
        payload_json=json.dumps(payload or {}),
        max_retries=max_retries,
        status="pending",
        attempts=0,
        updated_at=datetime.now(UTC),
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    return job


def get_job(session: Session, job_id: int) -> WorkflowJob | None:
    return session.get(WorkflowJob, job_id)


def list_jobs(session: Session) -> list[WorkflowJob]:
    return list(session.exec(select(WorkflowJob)).all())


def list_jobs_by_status(session: Session, status: str) -> list[WorkflowJob]:
    statement = select(WorkflowJob).where(WorkflowJob.status == status)
    return list(session.exec(statement).all())


def mark_job_pending(session: Session, job: WorkflowJob) -> WorkflowJob:
    job.status = "pending"
    job.updated_at = datetime.now(UTC)

    session.add(job)
    session.commit()
    session.refresh(job)

    return job