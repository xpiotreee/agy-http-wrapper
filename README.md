# AGY OpenAI Proxy API

A local OpenAI-compatible API wrapper for the agy CLI. It enables the integration of agy with ai tools using the standard chat completion protocol with streaming support (SSE).

## Prerequisites

* Docker
* Docker Compose

## Installation and Setup

1. Start the container in the background:
   ```bash
   docker compose up -d --build
   ```

2. Log in to the agy CLI inside the container:
   ```bash
   docker compose exec agy-api agy login
   ```
   Follow the instructions in the terminal to complete the authorization via a browser on your host machine. The login session will be persistently stored in the docker volume.

## Testing the API

### Streaming Mode (stream=true)

```bash
curl -N -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "default",
    "messages": [
      {
        "role": "user",
        "content": "Write a short poem about programming in Python."
      }
    ],
    "stream": true
  }'
```

### Non-Streaming Mode (stream=false)

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "default",
    "messages": [
      {
        "role": "user",
        "content": "What is the capital of France?"
      }
    ],
    "stream": false
  }'
```
