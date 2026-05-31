import json
from pathlib import Path
from typing import Any

from sqlmodel import Session

from ai_eval_workflow_orchestrator.models import WorkflowSummary
from ai_eval_workflow_orchestrator.scheduler import list_jobs


def model_to_dict(model: WorkflowSummary) -> dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump()

    return model.dict()


def generate_workflow_summary(session: Session) -> WorkflowSummary:
    jobs = list_jobs(session)

    total_jobs = len(jobs)
    pending_jobs = sum(job.status == "pending" for job in jobs)
    running_jobs = sum(job.status == "running" for job in jobs)
    completed_jobs = sum(job.status == "completed" for job in jobs)
    failed_jobs = sum(job.status == "failed" for job in jobs)
    total_attempts = sum(job.attempts for job in jobs)

    average_attempts = (
        round(total_attempts / total_jobs, 2)
        if total_jobs > 0
        else 0.0
    )

    success_rate = (
        round((completed_jobs / total_jobs) * 100, 2)
        if total_jobs > 0
        else 0.0
    )

    return WorkflowSummary(
        total_jobs=total_jobs,
        pending_jobs=pending_jobs,
        running_jobs=running_jobs,
        completed_jobs=completed_jobs,
        failed_jobs=failed_jobs,
        total_attempts=total_attempts,
        average_attempts=average_attempts,
        success_rate=success_rate,
    )


def save_summary_json(summary: WorkflowSummary, output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(model_to_dict(summary), indent=2),
        encoding="utf-8",
    )