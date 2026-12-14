# Waypoint Travel AI — Simple AWS ECS Demo

This version keeps the existing React + FastAPI + LangGraph travel application and uses a deliberately small Terraform setup to demonstrate ECS Fargate deployment.

## Architecture

- One VPC.
- Two public subnets across two Availability Zones.
- Two private subnets for RDS PostgreSQL.
- One public Application Load Balancer.
- Two ECS Fargate services: React/Nginx and FastAPI.
- Two ECR repositories.
- One RDS PostgreSQL instance for LangGraph checkpoints.
- One Secrets Manager secret for provider keys and the database URL.
- CloudWatch log groups.
- GitHub Actions OIDC role for CI/CD.

**Cost-saving demo choice:** ECS tasks run in public subnets with public IPs so they can reach AI Credits, Tavily, AviationStack and OpenWeather without a NAT Gateway. Their security group only allows inbound application traffic from the ALB. PostgreSQL stays in private subnets and accepts connections only from the ECS security group. This is a learning/demo network layout, not the recommended final production layout. For production, move ECS tasks to private subnets and add NAT Gateway or the required VPC endpoints.

## 1. What Terraform creates

| Resource | Purpose |
|---|---|
| VPC + subnets + Internet Gateway | Basic AWS network |
| Security groups | ALB → ECS → PostgreSQL access |
| ECR repositories | Store frontend and backend images |
| RDS PostgreSQL | Persist LangGraph checkpoints |
| Secrets Manager | Inject provider keys and DATABASE_URL |
| ECS cluster + task definitions + services | Run the two containers |
| ALB + target groups | `/` goes to React; `/api/*` and `/health` go to FastAPI |
| IAM roles | Allow ECS to pull images/read secrets and GitHub to deploy |
| CloudWatch log groups | Container logs |

There is no NAT Gateway, private ECS subnet tier, HTTPS listener, autoscaling, or multi-AZ RDS in this demo.

## 2. Prerequisites

- AWS account and AWS CLI configured locally.
- Terraform 1.10+.
- Docker Desktop.
- Git and a GitHub repository.
- Fresh AI Credits, Tavily, AviationStack and OpenWeather API keys.

The default region is `ap-south-1` (Mumbai).

## 3. Create GitHub OIDC provider once

In AWS IAM → Identity providers → Add provider:

- Provider type: OpenID Connect
- Provider URL: `https://token.actions.githubusercontent.com`
- Audience: `sts.amazonaws.com`

Copy the provider ARN.

## 4. Configure Terraform variables

From PowerShell:

```powershell
cd terraform
Copy-Item terraform.tfvars.example terraform.tfvars
notepad terraform.tfvars
```

Set:
- Provider API keys.
- GitHub OIDC provider ARN.
- GitHub owner.
- GitHub repository name.

Use fresh API credentials. Do not commit `terraform.tfvars`.

## 5. Create AWS infrastructure

Run:

```powershell
terraform fmt -recursive
terraform init
terraform validate
terraform plan
terraform apply
```

Review the plan before approving `apply`.

Terraform creates ECS services with desired count zero. The GitHub Actions workflow starts them after it pushes the first real images to ECR.

## 6. Configure GitHub Actions variables

After Terraform finishes, run:

```powershell
terraform output
```

In GitHub → Settings → Secrets and variables → Actions → Variables, add:

| Variable | Value |
|---|---|
| `AWS_REGION` | `ap-south-1` |
| `AWS_ROLE_ARN` | `github_actions_role_arn` output |
| `ECR_FRONTEND` | `ecr_frontend_repository_name` output |
| `ECR_BACKEND` | `ecr_backend_repository_name` output |
| `ECS_CLUSTER` | `ecs_cluster_name` output |
| `ECS_FRONTEND_SERVICE` | `ecs_frontend_service_name` output |
| `ECS_BACKEND_SERVICE` | `ecs_backend_service_name` output |
| `ECS_FRONTEND_TASK_FAMILY` | `frontend_task_definition_family` output |
| `ECS_BACKEND_TASK_FAMILY` | `backend_task_definition_family` output |

## 7. Deploy the application

From the repository root:

```powershell
git add .
git commit -m "Deploy Waypoint Travel AI to ECS"
git push origin main
```

GitHub Actions will:
1. Authenticate to AWS using OIDC.
2. Build the React and FastAPI Docker images.
3. Push both images to ECR.
4. Update the Terraform-created task definition image references.
5. Register new task definition revisions.
6. Set ECS desired count to one and wait for both services to stabilize.

The backend task definition intentionally does not override the Docker image's CMD, so the backend Dockerfile starts Uvicorn.

## 8. Verify

Get the load balancer DNS name:

```powershell
terraform output -raw alb_dns_name
```

Test:

```powershell
curl.exe http://YOUR_ALB_DNS/
curl.exe http://YOUR_ALB_DNS/health
curl.exe http://YOUR_ALB_DNS/api/v1/health
```

The ALB sends `/api/*` and `/health` to FastAPI. The React frontend calls relative `/api/...` URLs.

CloudWatch log groups:
- `/ecs/waypoint-travel-demo/frontend`
- `/ecs/waypoint-travel-demo/backend`

## 9. Important notes

- RDS is required because this application uses PostgreSQL-backed LangGraph checkpoints.
- The RDS instance is single-AZ and configured for a disposable demo. It has deletion protection disabled and skips the final snapshot. Do not use this database for important data without changing those settings.
- Terraform sensitive values are still stored in Terraform state. Keep state private, encrypted and access-controlled. Do not commit state files or `terraform.tfvars`.
- The ECS tasks have public IPs in this simplified demo. Their security group blocks direct inbound traffic except from the ALB, but production deployments should use private ECS subnets.
- ALB, RDS and Fargate incur charges while running. Destroy the demo when finished if you no longer need it.
- No live AWS deployment is performed by this package. Run `terraform validate`, inspect `terraform plan`, then test in your own AWS account.

## 10. Cleanup

When you are finished and have no data to retain:

```powershell
cd terraform
terraform destroy
```

This deletes the demo infrastructure, including the RDS database. Confirm that you do not need the database contents before destroying it.
