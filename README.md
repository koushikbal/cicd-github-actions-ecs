# CI/CD with GitHub Actions to AWS ECS

[![CI](https://github.com/koushikbal/cicd-github-actions-ecs/actions/workflows/ci.yml/badge.svg)](https://github.com/koushikbal/cicd-github-actions-ecs/actions/workflows/ci.yml)

A small Python API with the kind of pipeline I set up for teams that are still deploying by hand. Every pull request gets linted, tested, built and scanned. Every merge to `main` builds one Docker image and promotes it through dev, staging and prod, with approvals before staging and prod and an automatic rollback if a deploy goes bad.

The app itself is deliberately simple. The pipeline is the point.

## How it flows

```mermaid
flowchart LR
    PR[Pull request] --> CI
    subgraph CI [CI workflow]
        L[Ruff lint] --> T[Pytest + coverage]
        T --> B[Docker build]
        B --> S[Container smoke test]
        S --> V[Trivy scan]
    end
    M[Merge to main] --> P[Build + push to ECR]
    P --> D1[Deploy dev]
    D1 --> A1{Approve}
    A1 --> D2[Deploy staging]
    D2 --> A2{Approve}
    A2 --> D3[Deploy prod]
    D1 -.health check fails.-> R[Roll back to previous task definition]
```

## What's in the pipeline

**On every pull request (`ci.yml`)**
- `ruff` for linting
- `pytest` with an 80% coverage gate
- `hadolint` on the Dockerfile
- Docker build, then the container is started and `/health` is checked before anything is called "passing"
- Trivy scan that fails the build on fixable HIGH or CRITICAL vulnerabilities

**On merge to main (`deploy.yml` + `_deploy-ecs.yml`)**
- Logs in to AWS with OIDC. There are no AWS access keys stored in GitHub.
- Builds the image once and tags it with the short commit SHA, so dev, staging and prod all run the exact same image
- Deploys to ECS Fargate and waits for the service to be stable
- Runs a smoke test against the environment's URL
- If the deploy or the smoke test fails, it puts the service back on the previous task definition
- Staging and prod are GitHub environments with required reviewers, so nothing reaches prod without a person approving it
- Deploy steps live in one reusable workflow, so adding a new environment is three lines

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
uvicorn app.main:app --reload
```

Or with Docker:

```bash
docker build -t orders-api .
docker run -p 8000:8000 orders-api
curl localhost:8000/health
```

## Deploying to your own AWS account

The deploy workflow skips itself until AWS is configured, so the repo stays green on a fresh clone. To turn it on, follow [docs/setup.md](docs/setup.md). It covers the ECR repo, ECS services, the OIDC role and the GitHub variables.

## Project layout

```
app/                     FastAPI service
tests/                   pytest tests
Dockerfile               multi-stage build, runs as a non-root user
.github/workflows/
  ci.yml                 lint, test, build, smoke test, scan
  deploy.yml             build once, promote dev -> staging -> prod
  _deploy-ecs.yml        reusable ECS deploy with rollback
.aws/                    example task definition
docs/setup.md            one-time AWS setup
```

## Why it's built this way

- **OIDC instead of access keys.** Keys in CI secrets get leaked and never rotated. A role that only this repo can assume is safer and there's nothing to rotate.
- **Build once, promote the same image.** Rebuilding per environment means prod might not be running what you tested in staging.
- **Two layers of rollback.** The ECS circuit breaker catches tasks that won't start. The pipeline's rollback catches deploys that start fine but fail the smoke test.
- **Smoke test the container in CI.** A green unit test run doesn't mean the image actually boots.
