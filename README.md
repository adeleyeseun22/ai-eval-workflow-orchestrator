![Python CI](https://github.com/adeleyeseun22/ai-eval-workflow-orchestrator/actions/workflows/ci.yml/badge.svg)

# AI Evaluation Workflow Orchestrator

A Python workflow orchestration system for scheduling, running, retrying, and tracking AI evaluation and data processing jobs.

This project demonstrates production-style Python engineering for AI infrastructure workflows, including job creation, state tracking, retry handling, SQLite persistence, workflow execution, and summary reporting.

---

## Why This Project Matters

AI evaluation systems often depend on repeatable workflows: validating data, running model evaluations, executing data pipelines, retrying failed jobs, and tracking job outcomes.

This project provides a lightweight orchestration system that manages AI workflow jobs from creation to completion, including retry logic and job status reporting.

---

## Features

- Create workflow jobs from the command line
- Store jobs in SQLite
- Track job status:
  - pending
  - running
  - completed
  - failed
- Run all pending jobs
- Retry failed jobs with retry limits
- Store job payloads as JSON
- Store execution results as JSON
- Track attempts and last error messages
- Generate workflow summary reports
- Includes automated tests with `pytest`
- Uses a clean `src/` Python package structure

---

## Tech Stack

- Python
- SQLModel
- SQLite
- Pydantic
- Typer
- Rich
- Pytest
- Ruff
- Mypy

---

## Project Structure

```text
ai-eval-workflow-orchestrator/
│
├── reports/
│
├── src/
│   └── ai_eval_workflow_orchestrator/
│       ├── __init__.py
│       ├── models.py
│       ├── database.py
│       ├── scheduler.py
│       ├── runner.py
│       ├── reporter.py
│       └── cli.py
│
├── tests/
│   └── test_workflow.py
│
├── README.md
├── requirements.txt
├── pyproject.toml
└── .gitignore