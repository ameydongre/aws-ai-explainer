# AWS AI Explainer

AWS AI Explainer is a production-style GenAI service built on AWS.  
It exposes a simple HTTP API that explains AWS services using Amazon Bedrock foundation models such as Amazon Titan and Anthropic Claude.

This project is meant as a hands-on learning and portfolio project for AWS GenAI, serverless architecture, and real-world debugging.

---

## Architecture Overview

Client (curl / Postman / UI)
→ API Gateway (HTTP API)
→ AWS Lambda (Python)
→ Amazon Bedrock (Titan / Claude models)
→ Amazon S3 (request and response logs)

---

## What This Project Does

- Exposes a POST API endpoint: `/explain`
- Uses API Gateway with API key protection
- Invokes Amazon Bedrock models from Lambda
- Allows model selection at runtime (Titan, Claude, etc.)
- Uses inference profiles where required (for example, Claude Sonnet 4.5)
- Logs prompts and AI responses to Amazon S3 for auditing and debugging
- Uses safe allow-lists and defensive input handling

---

## Repository Structure

aws-ai-explainer/
  lambda/
    app.py        (Lambda function code)
  scripts/
    curl_examples.sh
  README.md
  .gitignore

---

## API Usage

Endpoint:
POST /explain

Request body example:

{
  "service": "Amazon EC2",
  "model": "titan"
}

Supported model values (examples):
- titan      (Amazon Titan Text Express)
- haiku3     (Claude 3 Haiku)
- sonnet3    (Claude 3 Sonnet)
- sonnet45   (Claude Sonnet 4.5 via inference profile)

Model availability depends on Amazon Bedrock model access being enabled.

---

## Example API Response

{
  "service": "Amazon EC2",
  "model": "titan",
  "model_id": "amazon.titan-text-express-v1",
  "explanation": "Amazon EC2 provides scalable compute capacity in the AWS Cloud...",
  "log_s3_key": "logs/Amazon EC2/2026-01-05T06:36:20Z_abc123.json"
}

---

## Setup Requirements

1. Lambda Environment Variables

Set the following environment variable on the Lambda function:

BUCKET_NAME
- The S3 bucket name where request and response logs are stored

Optional:
DEFAULT_MODEL_KEY
- Default model key (for example: titan)

---

2. IAM Permissions

The Lambda execution role must allow:
- bedrock:InvokeModel
- s3:PutObject on the logging bucket
- CloudWatch Logs permissions

For learning purposes, managed policies were used.  
For production, least-privilege policies should be applied.

---

3. Amazon Bedrock

- Enable model access in the Amazon Bedrock console
- Some models (for example Claude Sonnet 4.5) require inference profiles
- The model IDs used in the code must exactly match those shown in your Bedrock console

---

## Example curl Command

curl -X POST https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/explain \
  -H "Content-Type: application/json" \
  -H "x-api-key: YOUR_API_KEY" \
  -d '{"service":"Amazon S3","model":"titan"}'

---

## Why This Project Exists

This project demonstrates:
- Real-world GenAI integration on AWS
- Practical Amazon Bedrock invocation patterns
- Secure serverless API design
- Logging, observability, and debugging in Lambda

The goal is to keep the code readable, extensible, and realistic.

---

## Possible Next Improvements

- Add Retrieval-Augmented Generation (RAG)
- Add request validation with JSON schema
- Add per-model usage and cost tracking
- Replace API keys with IAM or Cognito authentication
- Add a simple frontend UI

---

## License

MIT (or your preferred license)

