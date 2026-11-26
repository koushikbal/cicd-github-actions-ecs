# Setting up AWS for this pipeline

This is a one-time setup. After that, every merge to `main` deploys on its own.

## 1. Create the AWS resources

You need:

- An ECR repository (for example `orders-api`)
- An ECS cluster and one Fargate service per environment (`dev`, `staging`, `prod`)
- A task definition per environment. Use `.aws/task-definition.example.json` as the starting point and register it once:

  ```bash
  aws ecs register-task-definition --cli-input-json file://.aws/task-definition.example.json
  ```

Turn on the ECS deployment circuit breaker with rollback on each service. ECS will then roll back by itself if new tasks keep failing health checks, and the pipeline's rollback step is a second safety net.

## 2. Let GitHub log in to AWS without access keys

Create an IAM OIDC identity provider for `token.actions.githubusercontent.com`, then a role GitHub can assume. Limit the trust policy to this repo:

```json
{
  "Effect": "Allow",
  "Principal": { "Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com" },
  "Action": "sts:AssumeRoleWithWebIdentity",
  "Condition": {
    "StringEquals": { "token.actions.githubusercontent.com:aud": "sts.amazonaws.com" },
    "StringLike": { "token.actions.githubusercontent.com:sub": "repo:<GITHUB_USER>/cicd-github-actions-ecs:*" }
  }
}
```

Give the role only what the pipeline needs: push to the one ECR repo, read and register task definitions, update the services, and `iam:PassRole` on the task execution role.

My Terraform baseline repo creates this role for you: see `terraform-aws-secure-baseline`.

## 3. Add the variables in GitHub

**Repository variables** (Settings > Secrets and variables > Actions > Variables):

| Name | Example |
|---|---|
| `AWS_ROLE_ARN` | `arn:aws:iam::123456789012:role/github-deploy` |
| `AWS_REGION` | `ca-central-1` |
| `ECR_REPOSITORY` | `orders-api` |

**Environments** (Settings > Environments): create `dev`, `staging` and `prod`. In each one, add:

| Name | Example |
|---|---|
| `ECS_CLUSTER` | `orders-dev` |
| `ECS_SERVICE` | `orders-api` |
| `ECS_TASK_FAMILY` | `orders-api-dev` |
| `APP_URL` (optional) | `https://dev.example.com` |

On `staging` and `prod`, turn on **Required reviewers**. The pipeline will stop and wait for someone to approve before it deploys there.

None of these values are secrets, because the pipeline uses OIDC instead of access keys.
