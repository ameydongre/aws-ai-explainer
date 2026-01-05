#!/usr/bin/env bash
API_URL="https://vif2wirz11.execute-api.us-east-1.amazonaws.com/explain"
API_KEY=""

echo "Titan:"
curl -s -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"service":"Amazon EC2","model":"titan"}' | jq .

echo "Claude Sonnet 4.5:"
curl -s -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"service":"Amazon EC2","model":"sonnet45"}' | jq .

