import json
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from sqlmodel import Session

from ai_eval_workflow_orchestrator.database import create_db_and_tables, engine
from ai_eval_workflow_orchestrator.reporter import (
    generate_workflow_summary,
    save_summary_json,
)
from ai_eval_workflow_orchestrator.runner import retry_failed_jobs, run_pending_jobs
from ai_eval_workflow_orchestrator.scheduler import create_job, list_jobs

app = typer.Typer(
    help="Schedule, run, retry, and track AI evaluation workflow jobs.",
    no_args_is_help=True,
)

console = Console()


@app.callback()
def cli() -> None:
    """
    AI evaluation workflow orchestrator command-line interface.
    """
    create_db_and_tables()


@app.command()
def create(
    job_name: Annotated[
        str,
        typer.Argument(help="Human-readable name for the workflow job."),
    ],
    job_type: Annotated[
        str,
        typer.Argument(help="Type of job, such as data_validation or model_evaluation."),
    ],
    payload: Annotated[
        str,
        typer.Option(
            "--payload",
            "-p",
            help="JSON payload for the job.",
        ),
    ] = "{}",
    max_retries: Annotated[
        int,
        typer.Option(
            "--max-retries",
            "-r",
            help="Maximum retry attempts after failure.",
        ),
    ] = 1,
) -> None:
    """
    Create a new workflow job.
    """
    try:
        parsed_payload = json.loads(payload)

        if not isinstance(parsed_payload, dict):
            raise ValueError("Payload must be a JSON object.")

        with Session(engine) as session:
            job = create_job(
                session=session,
                job_name=job_name,
                job_type=job_type,
                payload=parsed_payload,
                max_retries=max_retries,
            )

        console.print(f"Created job [bold green]{job.id}[/bold green]: {job.job_name}")

    except Exception as error:
        console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1) from error


@app.command("list")
def list_workflow_jobs() -> None:
    """
    List all workflow jobs.
    """
    with Session(engine) as session:
        jobs = list_jobs(session)

    table = Table(title="Workflow Jobs")
    table.add_column("ID")
    table.add_column("Name")
    table.add_column("Type")
    table.add_column("Status")
    table.add_column("Attempts")
    table.add_column("Max Retries")
    table.add_column("Last Error")

    for job in jobs:
        table.add_row(
            str(job.id),
            job.job_name,
            job.job_type,
            job.status,
            str(job.attempts),
            str(job.max_retries),
            job.last_error or "",
        )

    console.print(table)


@app.command("run-pending")
def run_pending() -> None:
    """
    Run all pending workflow jobs.
    """
    with Session(engine) as session:
        results = run_pending_jobs(session)

    console.print(f"Ran [bold green]{len(results)}[/bold green] pending job(s).")


@app.command("retry-failed")
def retry_failed() -> None:
    """
    Retry failed workflow jobs that still have retry attempts available.
    """
    with Session(engine) as session:
        results = retry_failed_jobs(session)

    console.print(f"Retried [bold green]{len(results)}[/bold green] failed job(s).")


@app.command("summary")
def summary(
    output_file: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Path where the workflow summary JSON should be saved.",
        ),
    ] = Path("reports/workflow_summary.json"),
) -> None:
    """
    Generate a workflow summary report.
    """
    with Session(engine) as session:
        workflow_summary = generate_workflow_summary(session)

    save_summary_json(workflow_summary, output_file)

    console.print(
        Panel(
            f"""
AI EVALUATION WORKFLOW SUMMARY
==============================

Total jobs: {workflow_summary.total_jobs}
Pending jobs: {workflow_summary.pending_jobs}
Running jobs: {workflow_summary.running_jobs}
Completed jobs: {workflow_summary.completed_jobs}
Failed jobs: {workflow_summary.failed_jobs}

Total attempts: {workflow_summary.total_attempts}
Average attempts: {workflow_summary.average_attempts}
Success rate: {workflow_summary.success_rate}%
""".strip(),
            title="Workflow Summary",
            expand=False,
        )
    )

    console.print(f"\nSummary saved to: [bold green]{output_file}[/bold green]")


def main() -> None:
    app()


if __name__ == "__main__":
    main()