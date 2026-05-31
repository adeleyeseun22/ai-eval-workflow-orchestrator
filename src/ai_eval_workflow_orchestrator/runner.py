import json
from datetime import UTC, datetime
from time import perf_counter

from sqlmodel import Session

from ai_eval_workflow_orchestrator.models import JobRunResult, WorkflowJob
from ai_eval_workflow_orchestrator.scheduler import get_job, list_jobs_by_status


def load_payload(job: WorkflowJob) -> dict[str, object]:
    try:
        payload = json.loads(job.payload_json)
    except json.JSONDecodeError:
        return {}

    if not isinstance(payload, dict):
        return {}

    return payload


def execute_job(job: WorkflowJob) -> dict[str, object]:
    payload = load_payload(job)

    if payload.get("should_fail") is True:
        raise RuntimeError("Job failed because payload requested failure.")

    if job.job_type == "data_validation":
        return {
            "message": "Data validation completed successfully.",
            "records_checked": payload.get("records_checked", 0),
        }

    if job.job_type == "model_evaluation":
        return {
            "message": "Model evaluation completed successfully.",
            "model_name": payload.get("model_name", "unknown_model"),
            "score": payload.get("score", 1.0),
        }

    if job.job_type == "data_pipeline":
        return {
            "message": "Data pipeline completed successfully.",
            "output_rows": payload.get("output_rows", 0),
        }

    return {
        "message": "Generic workflow job completed successfully.",
        "job_type": job.job_type,
    }


def run_job(session: Session, job_id: int) -> JobRunResult | None:
    job = get_job(session, job_id)

    if job is None:
        return None

    job.status = "running"
    job.attempts += 1
    job.updated_at = datetime.now(UTC)

    session.add(job)
    session.commit()
    session.refresh(job)

    start_time = perf_counter()

    try:
        result = execute_job(job)
        runtime_ms = round((perf_counter() - start_time) * 1000, 2)
        result["runtime_ms"] = runtime_ms

        job.status = "completed"
        job.result_json = json.dumps(result)
        job.last_error = None
        job.updated_at = datetime.now(UTC)

        session.add(job)
        session.commit()
        session.refresh(job)

        return JobRunResult(
            job_id=job.id or 0,
            job_name=job.job_name,
            job_type=job.job_type,
            status=job.status,
            attempts=job.attempts,
            result=result,
            error=None,
        )

    except Exception as error:
        job.status = "failed"
        job.last_error = str(error)
        job.result_json = "{}"
        job.updated_at = datetime.now(UTC)

        session.add(job)
        session.commit()
        session.refresh(job)

        return JobRunResult(
            job_id=job.id or 0,
            job_name=job.job_name,
            job_type=job.job_type,
            status=job.status,
            attempts=job.attempts,
            result={},
            error=str(error),
        )


def run_pending_jobs(session: Session) -> list[JobRunResult]:
    pending_jobs = list_jobs_by_status(session, "pending")
    results: list[JobRunResult] = []

    for job in pending_jobs:
        if job.id is None:
            continue

        result = run_job(session, job.id)

        if result is not None:
            results.append(result)

    return results


def retry_failed_jobs(session: Session) -> list[JobRunResult]:
    failed_jobs = list_jobs_by_status(session, "failed")
    results: list[JobRunResult] = []

    for job in failed_jobs:
        if job.id is None:
            continue

        if job.attempts > job.max_retries:
            continue

        result = run_job(session, job.id)

        if result is not None:
            results.append(result)

    return results