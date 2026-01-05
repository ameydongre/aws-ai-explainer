import json
import boto3
import os
import datetime
import uuid
import base64

# ---- AWS clients (created outside handler for reuse) ----
REGION = os.getenv("AWS_REGION", "us-east-1")
bedrock = boto3.client("bedrock-runtime", region_name=REGION)
s3 = boto3.client("s3")

# ---- CONFIG ----
# Prefer setting BUCKET_NAME as a Lambda Environment Variable.
BUCKET_NAME = os.getenv("BUCKET_NAME", "aws-ai-explainer-logs-amey")

# Default model key if request doesn't specify one
DEFAULT_MODEL_KEY = os.getenv("DEFAULT_MODEL_KEY", "titan")

# IMPORTANT:
# - Keep this as an allow-list so nobody can pass arbitrary model IDs.
# - Update Claude 4/4.5 IDs to EXACTLY match what your Bedrock console shows.
ALLOWED_MODELS = {
    # Titan (fast/cheap, good default)
    "titan": "amazon.titan-text-express-v1",

    # Claude 3 (examples)
    "haiku3": "anthropic.claude-3-haiku-20240307-v1:0",
    "sonnet3": "anthropic.claude-3-sonnet-20240229-v1:0",
    "opus3": "anthropic.claude-3-opus-20240229-v1:0",

    # Claude 4 / 4.5 (REPLACE with your console's exact IDs if different)
    "sonnet4": "anthropic.claude-sonnet-4-20250514-v1:0",
    "opus4": "anthropic.claude-opus-4-20250514-v1:0",
    "sonnet45": "global.anthropic.claude-sonnet-4-5-20250929-v1:0",
}

def _parse_event_body(event: dict) -> dict:
    """
    Supports:
    - API Gateway HTTP API (event['body'] is a JSON string, maybe base64)
    - Direct Lambda test (event already a dict with keys)
    """
    # If API Gateway sends body:
    if isinstance(event, dict) and "body" in event:
        raw_body = event.get("body") or "{}"

        if event.get("isBase64Encoded"):
            raw_body = base64.b64decode(raw_body).decode("utf-8")

        if isinstance(raw_body, str):
            raw_body = raw_body.strip()
            return json.loads(raw_body) if raw_body else {}
        # Sometimes body can already be a dict
        if isinstance(raw_body, dict):
            return raw_body
        return {}

    # If direct invoke uses event as body:
    if isinstance(event, dict):
        return event

    return {}

def _build_prompt(service_name: str) -> str:
    return f"""
You are an AWS Solutions Architect.
Explain the AWS service '{service_name}' in simple terms.

Return:
1. What it is
2. When to use it
3. Common mistakes

Keep it concise and practical.
""".strip()

def _invoke_bedrock(prompt: str, model_id: str) -> str:
    """
    Handles Claude (Anthropic) vs Titan request/response formats.
    """
    is_claude = ("anthropic.claude" in model_id)

    if is_claude:
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}],
        }
    else:
        body = {
            "inputText": prompt,
            "textGenerationConfig": {
                "maxTokenCount": 200,
                "temperature": 0.4,
                "topP": 0.9
            },
        }

    resp = bedrock.invoke_model(
        modelId=model_id,
        contentType="application/json",
        accept="application/json",
        body=json.dumps(body),
    )

    payload = json.loads(resp["body"].read())

    if is_claude:
        # Claude returns: {"content":[{"type":"text","text":"..."}], ...}
        return payload["content"][0]["text"]
    else:
        # Titan returns: {"results":[{"outputText":"..."}], ...}
        return payload["results"][0]["outputText"]

def _log_to_s3(service_name: str, model_key: str, model_id: str, prompt: str, answer: str, request_id: str) -> str:
    bucket = os.getenv("BUCKET_NAME")  # use env var at runtime (single source of truth)
    if not bucket:
        raise ValueError("BUCKET_NAME env var is missing")

    ts = datetime.datetime.utcnow().isoformat() + "Z"
    key = f"logs/{service_name}/{ts}_{uuid.uuid4().hex}.json"

    log_data = {
        "request_id": request_id,
        "timestamp_utc": ts,
        "service": service_name,
        "model_key": model_key,
        "model_id": model_id,
        "prompt": prompt,
        "response": answer,
        "region": REGION,
    }

    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(log_data, indent=2).encode("utf-8"),
        ContentType="application/json",
    )

    return key

def lambda_handler(event, context):
    try:
        print("DEBUG AWS_REGION:", os.getenv("AWS_REGION"))
        print("DEBUG BUCKET_NAME env:", os.getenv("BUCKET_NAME"))
        print("DEBUG BUCKET_NAME resolved:", BUCKET_NAME)

        print("Incoming event:", json.dumps(event)[:5000])  # avoid huge logs

        body = _parse_event_body(event)

        service_name = body.get("service", "Amazon S3")
        model_key = body.get("model", DEFAULT_MODEL_KEY)

        model_id = ALLOWED_MODELS.get(model_key)
        if not model_id:
            # safe fallback
            model_key = DEFAULT_MODEL_KEY if DEFAULT_MODEL_KEY in ALLOWED_MODELS else "titan"
            model_id = ALLOWED_MODELS[model_key]

        prompt = _build_prompt(service_name)
        answer = _invoke_bedrock(prompt, model_id)

        s3_key = _log_to_s3(
            service_name=service_name,
            model_key=model_key,
            model_id=model_id,
            prompt=prompt,
            answer=answer,
            request_id=getattr(context, "aws_request_id", "unknown"),
        )

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "service": service_name,
                "model": model_key,
                "model_id": model_id,
                "explanation": answer,
                "log_s3_key": s3_key
            })
        }

    except Exception as e:
        print("ERROR:", str(e))
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": str(e)})
        }

