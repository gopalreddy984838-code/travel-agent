output "aws_region" {
  value = var.aws_region
}

output "ecr_frontend_repository_url" {
  value = aws_ecr_repository.frontend.repository_url
}

output "ecr_backend_repository_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "ecr_frontend_repository_name" {
  value = aws_ecr_repository.frontend.name
}

output "ecr_backend_repository_name" {
  value = aws_ecr_repository.backend.name
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "ecs_frontend_service_name" {
  value = aws_ecs_service.frontend.name
}

output "ecs_backend_service_name" {
  value = aws_ecs_service.backend.name
}

output "frontend_task_definition_family" {
  value = aws_ecs_task_definition.frontend.family
}

output "backend_task_definition_family" {
  value = aws_ecs_task_definition.backend.family
}

output "alb_dns_name" {
  value = aws_lb.main.dns_name
}

output "rds_endpoint" {
  value = aws_db_instance.postgres.address
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}
output "aws_region" {
  value = var.aws_region
}

output "ecr_frontend_repository_url" {
  value = aws_ecr_repository.frontend.repository_url
}

output "ecr_backend_repository_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "ecr_frontend_repository_name" {
  value = aws_ecr_repository.frontend.name
}

output "ecr_backend_repository_name" {
  value = aws_ecr_repository.backend.name
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "ecs_frontend_service_name" {
  value = aws_ecs_service.frontend.name
}

output "ecs_backend_service_name" {
  value = aws_ecs_service.backend.name
}

output "frontend_task_definition_family" {
  value = aws_ecs_task_definition.frontend.family
}

output "backend_task_definition_family" {
  value = aws_ecs_task_definition.backend.family
}

output "alb_dns_name" {
  value = aws_lb.main.dns_name
}

output "rds_endpoint" {
  value = aws_db_instance.postgres.address
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}
