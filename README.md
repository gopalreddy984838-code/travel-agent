# Waypoint Travel AI

**Waypoint Travel AI** is a full-stack, multi-agent travel planning
application built with React, FastAPI, LangGraph, and the Model Context
Protocol (MCP).

A user submits a travel request in the web interface. A supervisor agent
extracts the trip requirements and selects specialist agents for flight
information, accommodation research, weather, and budget analysis. The
itinerary agent combines their results into a draft. The workflow then
pauses for the user to approve the draft or request changes before the
final response is generated.

The project is containerized with Docker and designed to run on **AWS
ECS with Fargate**. Terraform provisions the AWS infrastructure, and
GitHub Actions builds and deploys the frontend and backend images to
Amazon ECR and ECS.

> **Important:** This is a travel-planning assistant, not a booking
> platform. It does not reserve flights or hotels, process payments, or
> guarantee live fares and availability. Verify information with the
> relevant provider before making a booking.

------------------------------------------------------------------------

## Contents

-   [Features](#features)
-   [How the multi-agent workflow
    works](#how-the-multi-agent-workflow-works)
-   [MCP integrations](#mcp-integrations)
-   [Application architecture](#application-architecture)
-   [Technology stack](#technology-stack)
-   [Project structure](#project-structure)
-   [Run locally](#run-locally)
-   [Environment configuration](#environment-configuration)
-   [AWS architecture](#aws-architecture)
-   [Deploy to AWS](#deploy-to-aws)
-   [API endpoints](#api-endpoints)
-   [Observability and logging](#observability-and-logging)
-   [Known limitations and security
    notes](#known-limitations-and-security-notes)

------------------------------------------------------------------------

## Features

-   **Supervisor-based agent orchestration:** An LLM-powered supervisor
    analyzes a travel request, extracts trip constraints, and selects
    the specialist agents required.
-   **Specialist agents:** Flight, hotel, weather, budget, and itinerary
    agents handle distinct planning tasks.
-   **MCP tool integration:** External information is accessed through
    separate AviationStack, Tavily, and weather MCP servers.
-   **Human-in-the-loop:** The workflow pauses after producing a draft
    itinerary so the user can approve it or submit feedback.
-   **Resumable workflow:** LangGraph uses a thread ID to resume an
    interrupted workflow after user approval.
-   **PostgreSQL checkpointing:** An asynchronous PostgreSQL
    checkpointer persists LangGraph workflow state when `DATABASE_URL`
    is configured.
-   **Input guardrail:** The supervisor asks the LLM to determine
    whether the request is related to travel planning before proceeding.
-   **React interface:** Users can submit a travel request, inspect
    research results, review the draft, and approve or request
    revisions.
-   **Containerized services:** Frontend and backend have separate
    Dockerfiles and are deployed as separate ECS services.
-   **Infrastructure as Code:** Terraform defines the VPC, networking,
    ECR, ECS, ALB, RDS, IAM, Secrets Manager, and CloudWatch resources.
-   **Automated deployment:** GitHub Actions builds and pushes images
    and updates ECS task definitions and services.
-   **Optional observability:** Logfire instrumentation and Langfuse
    callbacks can be enabled using credentials.

## How the multi-agent workflow works

The application uses a LangGraph `StateGraph`. Agents exchange
information through a shared `TravelState`, which contains the user
request, extracted trip constraints, selected agents, agent results,
approval information, and final response.

### Agents and responsibilities

  -----------------------------------------------------------------------
  Agent                               Responsibility
  ----------------------------------- -----------------------------------
  **Supervisor agent**                Runs the travel-request guardrail,
                                      extracts trip constraints, chooses
                                      specialist agents, and explains the
                                      routing decision.

  **Flight agent**                    Retrieves airport and airline
                                      information through AviationStack
                                      MCP and asks the LLM to produce
                                      flight guidance.

  **Hotel agent**                     Searches for accommodation-related
                                      information through Tavily MCP.

  **Weather agent**                   Retrieves current weather and
                                      forecast information through the
                                      weather MCP server.

  **Budget agent**                    Uses the trip requirements and
                                      available research to assess budget
                                      feasibility, cost categories,
                                      risks, and possible savings.

  **Itinerary agent**                 Combines the available specialist
                                      results into a draft itinerary for
                                      review.

  **Human approval node**             Pauses execution using LangGraph's
                                      `interrupt()` and waits for
                                      approval or feedback.

  **Final response agent**            Produces a polished final plan
                                      based on the approval decision and
                                      any user feedback.
  -----------------------------------------------------------------------

### Workflow steps

1.  The user submits a travel request from the React application.
2.  FastAPI creates or reuses a workflow thread ID and invokes the
    graph.
3.  The supervisor runs an LLM-based input check to determine whether
    the request is a travel-planning request.
4.  If accepted, the supervisor extracts details such as destination,
    origin, duration, budget, travel style, and preferences.
5.  The supervisor selects the required agents. The graph follows a
    defined agent order when executing the selected specialists.
6.  Specialist agents retrieve information or generate their analysis.
7.  The itinerary agent combines the available results into a draft.
8.  The graph pauses at the human approval node.
9.  The user approves the draft or submits feedback through the
    frontend.
10. FastAPI resumes the graph using the same thread ID and
    `Command(resume=...)`.
11. The final response agent generates the final travel plan.

### Human-in-the-loop flow

The approval step is part of the LangGraph workflow.

-   The draft endpoint returns the thread ID and the interrupted graph
    state.
-   The frontend displays the draft itinerary.
-   The user can approve it or request revisions with optional feedback.
-   The approval endpoint resumes the saved graph execution using that
    thread ID.
-   PostgreSQL checkpointing allows the graph state to be persisted
    between requests when configured.

The current final response agent generates a response for both approval
and non-approval decisions. A request for revisions is therefore handled
as feedback to the final response step; the graph does not loop back
through all specialist agents for a second research cycle.

## MCP integrations

The backend starts three MCP servers as separate local subprocesses
using the active Python interpreter and stdio transport. The MCP client
discovers the tools and caches the tool list.

  ------------------------------------------------------------------------
  MCP server / provider   Tools used by the        Purpose
                          application              
  ----------------------- ------------------------ -----------------------
  **AviationStack**       `search_flights`,        Aviation and
                          `list_airports`,         airport/airline
                          `list_airlines`          information.

  **Tavily**              `tavily_search`          Web search for
                                                   accommodation and
                                                   travel information.

  **Weather /             `get_current_weather`,   Current weather and
  OpenWeatherMap**        `get_weather_forecast`   forecast information.
  ------------------------------------------------------------------------

The flight agent currently calls the airport and airline lookup tools.
It does not use the flight-search tool in its main planning function.
Flight fare ranges and some travel guidance are generated by the LLM,
not returned as verified live ticket quotes.

The MCP servers require their respective API credentials and working
network access. Tool results depend on the external provider's coverage,
API plan, and availability.

## Application architecture

``` mermaid
flowchart TD
    U[User] --> FE[React frontend]
    FE --> API[FastAPI API]
    API --> G[LangGraph workflow]
    G --> S[Supervisor agent and input check]

    S -->|Travel request accepted| R[Select specialist agents]
    S -->|Not a travel request| X[Return guardrail response]

    R --> F[Flight agent]
    R --> H[Hotel agent]
    R --> W[Weather agent]
    R --> B[Budget agent]

    F --> I[Itinerary agent]
    H --> I
    W --> I
    B --> I

    F -.-> MC[MCP client]
    H -.-> MC
    W -.-> MC
    MC -.-> A[AviationStack MCP]
    MC -.-> T[Tavily MCP]
    MC -.-> O[Weather MCP]

    S -.-> LLM[AI Credits LLM gateway]
    F -.-> LLM
    B -.-> LLM
    I -.-> LLM

    I --> HITL[Human approval interrupt]
    HITL -->|Resume with approval or feedback| FINAL[Final response agent]
    FINAL --> API
    X --> API
    API --> FE

    G -.-> DB[(PostgreSQL checkpoint)]
    API -.-> OBS[Logfire / Langfuse]
```

This is the logical application architecture. AWS hosting and request
routing are covered in the next section.

## Technology stack

  -----------------------------------------------------------------------
  Area                                Technologies
  ----------------------------------- -----------------------------------
  Frontend                            React 18, JavaScript, Vite

  UI libraries                        Lucide React, React Markdown,
                                      remark-gfm

  Backend                             Python, FastAPI, Uvicorn, Pydantic

  Agent orchestration                 LangGraph, LangChain

  LLM integration                     `ChatOpenAI` client configured for
                                      the AI Credits OpenAI-compatible
                                      endpoint

  MCP                                 MCP Python SDK, LangChain MCP
                                      adapters

  External tools                      AviationStack, Tavily,
                                      OpenWeatherMap

  Workflow persistence                PostgreSQL, Psycopg, LangGraph
                                      PostgreSQL checkpointer

  Observability                       Logfire, Langfuse, Python logging

  Frontend web server                 Nginx

  Containers                          Docker

  AWS compute                         Amazon ECS, AWS Fargate

  Container registry                  Amazon ECR

  Load balancing                      Application Load Balancer

  Database                            Amazon RDS for PostgreSQL

  Secrets                             AWS Secrets Manager

  Container logs                      Amazon CloudWatch Logs

  Infrastructure as Code              Terraform

  CI/CD                               GitHub Actions

  CI/CD authentication                AWS IAM and GitHub OIDC
  -----------------------------------------------------------------------

## Project structure

``` text
travel-agent-main/
├── .github/
│   └── workflows/
│       ├── check.yml             # Manually/push-triggered AWS OIDC check
│       └── deploy.yml            # Build, push, and deploy to ECS
│
├── backend/
│   ├── api/
│   │   ├── main.py               # FastAPI app and API endpoints
│   │   └── schemas.py            # Pydantic request/response schemas
│   ├── mcp_servers/
│   │   ├── aviation_mcp_server.py
│   │   ├── tavily_mcp_server.py
│   │   └── weather_mcp_server.py
│   ├── observability/
│   │   └── setup.py              # Logfire and Langfuse setup
│   ├── tests/
│   │   └── test_api_schemas.py
│   ├── legacy/
│   │   ├── aviation_weather_tavily_server.py
│   │   └── frontend_streamlit.py
│   ├── agents.py                 # Supervisor and specialist agents
│   ├── graph.py                  # LangGraph workflow and checkpointer
│   ├── state.py                  # Shared TravelState definition
│   ├── mcp_client.py             # MCP client and tool wrappers
│   ├── config.py                 # LLM and environment configuration
│   ├── check.py                  # MCP integration check script
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx               # Travel planning interface
│   │   ├── main.jsx
│   │   └── style.css
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.js
│
├── terraform/
│   ├── main.tf                   # AWS resources
│   ├── variables.tf              # Terraform inputs
│   ├── outputs.tf                # Useful resource outputs
│   └── versions.tf               # Providers and Terraform version
│
├── docker-compose.yml            # Local frontend, backend, and PostgreSQL
└── README.md
```

## Run locally

### Prerequisites

-   Python 3.11 or newer (the backend Dockerfile uses Python 3.13).
-   Node.js 20 and npm.
-   Docker Desktop / Docker Engine.
-   API credentials for the LLM provider and the MCP integrations you
    want to use.

### 1. Clone the repository

``` bash
git clone <your-repository-url>
cd travel-agent-main
```

### 2. Configure backend environment variables

Create a local `.env` file from the example:

**Windows PowerShell:**

``` powershell
Copy-Item backend/.env.example backend/.env
```

**Linux or macOS:**

``` bash
cp backend/.env.example backend/.env
```

Edit `backend/.env` and provide your own credentials. The example file
includes the main settings:

``` env
AI_CREDITS_API_KEY=
AI_CREDITS_BASE_URL=https://api.aicredits.in/v1
AI_CREDITS_MODEL=gpt-4o-mini

TAVILY_API_KEY=
AVIATION_STACK_API_KEY=
OPENWEATHER_API_KEY=

DATABASE_URL=postgresql://travelapp:local_dev_only@localhost:5432/travel_planning

LOGFIRE_TOKEN=
LOGFIRE_SERVICE_NAME=travel-planning-ai
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=
```

Do not commit the populated `.env` file.

### 3. Start the application with Docker Compose

From the repository root:

``` bash
docker compose up --build
```

Docker Compose starts:

-   PostgreSQL on port `5432`.
-   FastAPI on port `8000`.
-   React, built and served by Nginx, on port `5173`.

Open the frontend:

``` text
http://localhost:5173
```

Open FastAPI Swagger documentation:

``` text
http://localhost:8000/docs
```

Check backend health:

``` text
http://localhost:8000/api/v1/health
```

Stop the containers:

``` bash
docker compose down
```

To remove the local PostgreSQL volume and its data as well:

``` bash
docker compose down -v
```

### 4. Run services separately (optional)

**Backend**

``` bash
cd backend
python -m venv .venv
```

Activate the environment:

``` powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

``` bash
# Linux or macOS
source .venv/bin/activate
```

Install dependencies and start FastAPI:

``` bash
pip install -r requirements.txt
uvicorn api.main:api --reload --host 0.0.0.0 --port 8000
```

**Frontend**, in a separate terminal:

``` bash
cd frontend
npm ci
npm run dev
```

The Vite development server is configured to proxy `/api` requests to
`http://localhost:8000`.

## Environment configuration

  -----------------------------------------------------------------------
  Variable                            Purpose
  ----------------------------------- -----------------------------------
  `AI_CREDITS_API_KEY`                API key for the configured LLM
                                      gateway.

  `AI_CREDITS_BASE_URL`               OpenAI-compatible LLM API base URL.

  `AI_CREDITS_MODEL`                  Model name used by the LLM client.

  `TAVILY_API_KEY`                    Tavily MCP server credential.

  `AVIATION_STACK_API_KEY`            AviationStack MCP server
                                      credential.

  `OPENWEATHER_API_KEY`               Weather MCP server credential.

  `DATABASE_URL`                      PostgreSQL connection string used
                                      by LangGraph checkpointing.

  `LOGFIRE_TOKEN`                     Optional Logfire token.

  `LOGFIRE_SERVICE_NAME`              Optional Logfire service name.

  `LANGFUSE_PUBLIC_KEY`               Optional Langfuse public key.

  `LANGFUSE_SECRET_KEY`               Optional Langfuse secret key.

  `LANGFUSE_HOST`                     Optional Langfuse host.
  -----------------------------------------------------------------------

When `DATABASE_URL` is configured, the backend connects to PostgreSQL
and initializes the LangGraph PostgreSQL checkpointer at startup. When
it is empty, the graph is compiled without persistent checkpointing.

## AWS architecture

The Terraform configuration provisions an AWS environment for the
two-container application.

### AWS resources

  -----------------------------------------------------------------------
  Resource                            Purpose
  ----------------------------------- -----------------------------------
  VPC                                 Isolated application network.

  Two public subnets                  ALB and ECS task placement across
                                      two Availability Zones.

  Two database subnets                Subnet group for the private RDS
                                      database.

  Internet Gateway and public route   Internet route for public subnets.
  table                               

  Security groups                     Allow traffic from the ALB to ECS
                                      and from ECS to PostgreSQL.

  Two ECR repositories                Store frontend and backend
                                      container images.

  ECS cluster                         Hosts the frontend and backend ECS
                                      services.

  Fargate task definitions and        Run the React/Nginx and FastAPI
  services                            containers.

  Application Load Balancer           Public entry point with path-based
                                      routing.

  RDS PostgreSQL                      Stores LangGraph checkpoint state.

  Secrets Manager                     Holds application environment
                                      values injected into the backend
                                      task.

  CloudWatch log groups               Store frontend and backend
                                      container logs.

  IAM roles and policies              Allow ECS to pull images/read
                                      secrets and GitHub Actions to
                                      deploy.

  GitHub OIDC provider and IAM role   Allow GitHub Actions to assume an
                                      AWS role using a short-lived OIDC
                                      token.
  -----------------------------------------------------------------------

### AWS request routing

The ALB listens on HTTP port `80` and routes traffic as follows:

-   `/api/*` → backend target group → FastAPI container on port `8000`.
-   All other paths → frontend target group → Nginx container on port
    `80`.

``` text
                         Internet
                            |
                            v
                Application Load Balancer
                         HTTP :80
                            |
                 +----------+----------+
                 |                     |
           Default route           /api/*
                 |                     |
                 v                     v
          Frontend target        Backend target
             port 80                port 8000
                 |                     |
                 v                     v
           ECS Fargate            ECS Fargate
           React + Nginx            FastAPI
                                       |
                                       v
                                Private RDS
                                PostgreSQL
                                  port 5432
```

ECS tasks are placed in public subnets with public IP assignment so they
can pull images and reach external LLM/MCP APIs without a NAT Gateway.
The ECS security group only allows inbound application ports from the
ALB security group. RDS is configured as non-public in the database
subnets and accepts PostgreSQL traffic from the ECS security group.

This is a simplified learning/demo network design. See [Known
limitations and security notes](#known-limitations-and-security-notes)
before using it for production.

### Secrets and logs

Terraform creates an application secret in AWS Secrets Manager. The
backend ECS task definition injects selected keys from this secret as
container environment variables. The configuration includes the LLM
gateway, MCP providers, database URL, and optional observability
settings.

The ECS task definitions send container logs to separate CloudWatch log
groups:

-   `/ecs/<project-environment>/frontend`
-   `/ecs/<project-environment>/backend`

## Deploy to AWS

The project uses Terraform for infrastructure and GitHub Actions for
application deployment.

### 1. Prerequisites

-   An AWS account and permissions to create the resources defined in
    Terraform.
-   AWS CLI configured locally.
-   Terraform `1.10.0` or newer.
-   A GitHub repository containing this project.
-   Fresh API credentials for the LLM gateway and MCP providers.

The default Terraform region is `ap-south-1` (Mumbai).

### 2. Configure Terraform inputs

The Terraform input definitions are in `terraform/variables.tf`.
Required GitHub OIDC inputs include:

-   `github_oidc_provider_arn`
-   `github_owner`
-   `github_repository`
-   `github_branch`

Provider credentials and database settings are also supplied as
Terraform variables and passed into the Secrets Manager secret by the
configuration.

**Do not use credentials committed in a repository or archive.** Supply
fresh credentials through a secure local input method, and keep
`terraform.tfvars` out of source control.

From the repository root:

``` bash
cd terraform
terraform init
terraform fmt -recursive
terraform validate
terraform plan
terraform apply
```

Review the plan carefully before applying it. Terraform outputs include
ECR repository names, ECS cluster/service names, task definition
families, ALB DNS name, RDS endpoint, and the GitHub Actions role ARN.

### 3. Configure GitHub Actions variables and secret

After Terraform completes, use the Terraform outputs to configure the
repository under:

**GitHub → Settings → Secrets and variables → Actions**

Create these repository variables:

  -----------------------------------------------------------------------
  Variable                            Value
  ----------------------------------- -----------------------------------
  `AWS_REGION`                        Terraform `aws_region` output
                                      (default `ap-south-1`).

  `ECR_FRONTEND`                      `ecr_frontend_repository_name`
                                      output.

  `ECR_BACKEND`                       `ecr_backend_repository_name`
                                      output.

  `ECS_CLUSTER`                       `ecs_cluster_name` output.

  `ECS_FRONTEND_SERVICE`              `ecs_frontend_service_name` output.

  `ECS_BACKEND_SERVICE`               `ecs_backend_service_name` output.

  `ECS_FRONTEND_TASK_FAMILY`          `frontend_task_definition_family`
                                      output.

  `ECS_BACKEND_TASK_FAMILY`           `backend_task_definition_family`
                                      output.
  -----------------------------------------------------------------------

Create this repository secret:

  Secret           Value
  ---------------- -----------------------------------
  `AWS_ROLE_ARN`   `github_actions_role_arn` output.

The workflow references `AWS_ROLE_ARN` as a GitHub **secret** and the
other values as GitHub **variables**.

### 4. Deployment workflow

The `deploy.yml` workflow runs on:

-   Pushes to `main` that change files under `frontend/`, `backend/`, or
    `.github/workflows/deploy.yml`.
-   Manual execution using `workflow_dispatch`.

The workflow:

1.  Checks out the repository.
2.  Assumes the configured AWS IAM role using GitHub OIDC.
3.  Logs in to Amazon ECR.
4.  Creates a unique image tag using the commit SHA and GitHub run
    identifiers.
5.  Builds and pushes the frontend Docker image.
6.  Builds and pushes the backend Docker image.
7.  Reads the existing ECS task definitions and replaces the container
    image references.
8.  Registers new task definition revisions.
9.  Updates the backend and frontend ECS services and sets each desired
    count to one.
10. Waits for each ECS service to become stable.
11. Retrieves the frontend ALB URL and checks the frontend target
    health.

The `check.yml` workflow is separate. It runs on pushes to `main` and
manual dispatch to generate/inspect GitHub's OIDC token claims, assume
the AWS role, and verify the AWS identity with
`aws sts get-caller-identity`. It is an OIDC authentication check, not
an application test suite.

### 5. Verify the deployment

Get the ALB DNS name from Terraform:

``` bash
cd terraform
terraform output -raw alb_dns_name
```

Then test the application:

``` bash
curl http://YOUR_ALB_DNS/
curl http://YOUR_ALB_DNS/api/v1/health
```

The frontend URL is also written to the GitHub Actions run summary after
deployment.

## API endpoints

The actual FastAPI routes in `backend/api/main.py` are:

  --------------------------------------------------------------------------
  Method                  Endpoint                   Purpose
  ----------------------- -------------------------- -----------------------
  `GET`                   `/api/v1/health`           Reports backend and
                                                     graph initialization
                                                     status.

  `POST`                  `/api/v1/travel/draft`     Starts the travel
                                                     workflow and returns
                                                     the thread ID, status,
                                                     and graph result.

  `POST`                  `/api/v1/travel/approve`   Resumes an interrupted
                                                     workflow with an
                                                     approval decision and
                                                     optional feedback.

  `GET`                   `/api/v1/debug/env`        Debug endpoint
                                                     currently returns
                                                     process environment
                                                     variables. **Do not
                                                     expose this endpoint
                                                     publicly. Remove it or
                                                     restrict it before
                                                     deployment.**
  --------------------------------------------------------------------------

FastAPI documentation is available at:

``` text
http://localhost:8000/docs
```

### Example request: create a draft

`POST /api/v1/travel/draft`

``` json
{
  "user_id": "demo_user",
  "thread_id": null,
  "query": "Plan a 7-day trip to Japan from Bangalore for two people under ₹2,00,000."
}
```

### Example request: approve or request changes

`POST /api/v1/travel/approve`

``` json
{
  "thread_id": "THREAD_ID_RETURNED_BY_DRAFT_ENDPOINT",
  "approved": true,
  "feedback": ""
}
```

Use the actual `thread_id` returned by the draft endpoint. Set
`approved` to `false` and provide feedback when you want the final
response agent to take the requested changes into account.

## Observability and logging

The backend includes optional observability integrations:

-   **Logfire:** Can instrument the FastAPI application when
    `LOGFIRE_TOKEN` is configured.
-   **Langfuse:** A LangChain callback handler is created when the
    Langfuse public and secret keys are configured.
-   **Python logging:** The API logs startup, shutdown, workflow
    execution, approval processing, and exceptions.
-   **CloudWatch Logs:** ECS forwards frontend and backend container
    logs to separate log groups.

Observability setup is optional. If credentials are absent or an
integration fails to initialize, the setup code logs the issue and
continues without that integration.

## Known limitations and security notes

Read these points before sharing or deploying the project publicly.

1.  **Rotate exposed credentials.** The supplied
    `terraform/variables.tf` contains non-empty values in sensitive
    provider-key variables. Treat these credentials as compromised:
    revoke/rotate them with their providers, remove them from the
    source, and check Git history for prior exposure. Terraform's
    `sensitive = true` flag hides values in some CLI output; it does not
    remove them from source or Terraform state.
2.  **Remove the environment debug endpoint.** `/api/v1/debug/env`
    returns `dict(os.environ)` without authentication. It can expose API
    keys, database connection strings, and other secrets. Remove this
    route and the frontend environment-variable debug panel, or replace
    them with a safe, authenticated diagnostic that never returns secret
    values.
3.  **Review GitHub OIDC trust configuration.** The Terraform file
    defines a data policy document using the GitHub
    owner/repository/branch variables, but the IAM role resource
    contains a separate hard-coded `sub` condition. Make sure the role
    trust policy uses the intended repository and branch values and
    remove the hard-coded repository identity before reusing this
    configuration.
4.  **Review CORS configuration.** The Terraform secret currently sets
    `CORS_ORIGINS` to an empty string. The frontend and API are intended
    to be accessed through the same ALB origin, but set explicit trusted
    origins if the frontend is served separately.
5.  **Demo network layout.** ECS tasks run in public subnets with public
    IPs. Inbound application traffic is restricted to the ALB security
    group, but a production deployment should generally place tasks in
    private subnets and use suitable NAT or VPC endpoints for outbound
    access.
6.  **HTTP only.** The Terraform ALB listener is HTTP on port `80`; no
    HTTPS listener or certificate is configured. Add TLS and a domain
    before handling sensitive production traffic.
7.  **RDS is demo-oriented.** The database uses a small instance class,
    one-day backup retention, disabled deletion protection, and skips
    the final snapshot. Review availability, backups, retention, and
    deletion protection before production use.
8.  **Terraform state is sensitive.** The state can contain generated
    database credentials and application secret values. Store it in an
    encrypted, access-controlled backend. Never commit state files or
    populated `terraform.tfvars`.
9.  **MCP and LLM dependencies.** The workflow depends on external
    provider APIs, network access, credentials, rate limits, and
    response formats.
10. **Synchronous agent functions.** Several agent functions call
    asynchronous MCP wrappers with `asyncio.run()`. Test this execution
    pattern carefully in the actual FastAPI/LangGraph runtime;
    `asyncio.run()` cannot be called from a thread that already has a
    running event loop.
11. **Limited automated tests.** The included backend test file focuses
    on API schemas. The OIDC workflow checks AWS authentication; it does
    not run a full end-to-end test of the LLM, MCP tools, database, or
    deployed user journey.
12. **No guaranteed live flight quotes.** The flight agent currently
    uses airport and airline lookups, then asks the LLM to create flight
    guidance. Do not present model-generated fare ranges as confirmed
    ticket prices.
13. **AWS costs.** ALB, RDS, storage, and data transfer may incur
    charges even when ECS tasks are stopped. Terraform creates ECS
    services with desired count zero; the deployment workflow sets each
    service to one. Destroy resources when the demo is no longer needed
    and the database contents can be discarded.

------------------------------------------------------------------------

## Learning goals

This project demonstrates how multiple parts of an agentic AI
application fit together:

-   Designing supervisor and specialist agents with LangGraph.
-   Managing shared state and conditional graph routing.
-   Connecting external tools through MCP servers.
-   Building asynchronous API endpoints with FastAPI.
-   Implementing human approval and resumable graph execution.
-   Persisting workflow state with PostgreSQL checkpointing.
-   Building a React frontend for an AI application.
-   Containerizing frontend and backend services with Docker.
-   Provisioning AWS infrastructure with Terraform.
-   Deploying containers to ECS Fargate using ECR.
-   Authenticating GitHub Actions to AWS with OIDC.
-   Managing runtime configuration with Secrets Manager.
-   Collecting application and container logs with Logfire, Langfuse,
    and CloudWatch.

**Waypoint Travel AI** is a hands-on full-stack AI engineering project
that brings together agent orchestration, tool integration, API
development, frontend engineering, infrastructure as code, and cloud
deployment.
