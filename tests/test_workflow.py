from collections.abc import Generator

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from ai_eval_workflow_orchestrator.reporter import generate_workflow_summary
from ai_eval_workflow_orchestrator.runner import retry_failed_jobs, run_pending_jobs
from ai_eval_workflow_orchestrator.scheduler import create_job, list_jobs


@pytest.fixture(name="session")
def session_fixture() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        yield session


def test_create_job(session: Session) -> None:
    job = create_job(
        session=session,
        job_name="Validate annotation dataset",
        job_type="data_validation",
        payload={"records_checked": 100},
    )

    jobs = list_jobs(session)

    assert job.id is not None
    assert job.status == "pending"
    assert len(jobs) == 1


def test_run_pending_jobs_completes_successful_job(session: Session) -> None:
    create_job(
        session=session,
        job_name="Evaluate model outputs",
        job_type="model_evaluation",
        payload={"model_name": "model_alpha", "score": 0.92},
    )

    results = run_pending_jobs(session)
    jobs = list_jobs(session)

    assert len(results) == 1
    assert results[0].status == "completed"
    assert jobs[0].status == "completed"
    assert jobs[0].attempts == 1


def test_run_pending_jobs_marks_failed_job(session: Session) -> None:
    create_job(
        session=session,
        job_name="Failing validation job",
        job_type="data_validation",
        payload={"should_fail": True},
        max_retries=1,
    )

    results = run_pending_jobs(session)
    jobs = list_jobs(session)

    assert len(results) == 1
    assert results[0].status == "failed"
    assert jobs[0].status == "failed"
    assert jobs[0].attempts == 1
    assert jobs[0].last_error is not None


def test_retry_failed_jobs_uses_available_retry(session: Session) -> None:
    create_job(
        session=session,
        job_name="Retryable failing job",
        job_type="data_validation",
        payload={"should_fail": True},
        max_retries=1,
    )

    first_results = run_pending_jobs(session)
    retry_results = retry_failed_jobs(session)
    jobs = list_jobs(session)

    assert len(first_results) == 1
    assert len(retry_results) == 1
    assert jobs[0].status == "failed"
    assert jobs[0].attempts == 2


def test_generate_workflow_summary(session: Session) -> None:
    create_job(
        session=session,
        job_name="Successful job",
        job_type="data_pipeline",
        payload={"output_rows": 500},
    )
    create_job(
        session=session,
        job_name="Failed job",
        job_type="data_validation",
        payload={"should_fail": True},
    )

    run_pending_jobs(session)

    summary = generate_workflow_summary(session)

    assert summary.total_jobs == 2
    assert summary.completed_jobs == 1
    assert summary.failed_jobs == 1
    assert summary.total_attempts == 2
    assert summary.success_rate == 50.0