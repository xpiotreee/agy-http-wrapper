import asyncio
import json
import time
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from app.schemas import ChatCompletionRequest

app = FastAPI(title="AGY OpenAI Proxy API")

async def agy_stream_generator(prompt: str, model_name: str):
    completion_id = f"chatcmpl-{uuid.uuid4()}"
    created_time = int(time.time())
    
    cmd = ["agy", "--print", prompt, "--dangerously-skip-permissions"]
    if model_name:
        cmd.extend(["--model", model_name])

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    try:
        while True:
            chunk = await process.stdout.read(16)
            if not chunk:
                break
            
            chunk_data = {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created_time,
                "model": model_name,
                "choices": [
                    {
                        "index": 0,
                        "delta": {"content": chunk.decode('utf-8', errors='replace')},
                        "finish_reason": None
                    }
                ]
            }
            
            # Format protokołu SSE
            yield f"data: {json.dumps(chunk_data)}\n\n"
            await asyncio.sleep(0.001)

        yield "data: [DONE]\n\n"

    except Exception as e:
        error_data = {"error": {"message": str(e), "type": "internal_error"}}
        yield f"data: {json.dumps(error_data)}\n\n"
        yield "data: [DONE]\n\n"
        
    finally:
        if process.returncode is None:
            try:
                process.kill()
                await process.wait()
            except ProcessLookupError:
                pass

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    if not request.messages:
        raise HTTPException(status_code=400, detail="Wiadomości nie mogą być puste")
    
    last_user_message = request.messages[-1].content

    if request.stream:
        return StreamingResponse(
            agy_stream_generator(last_user_message, request.model),
            media_type="text/event-stream"
        )
    else:
        completion_id = f"chatcmpl-{uuid.uuid4()}"
        created_time = int(time.time())
        
        cmd = ["agy", "--print", last_user_message, "--dangerously-skip-permissions"]
        if request.model:
            cmd.extend(["--model", request.model])

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
            error_msg = stderr.decode('utf-8', errors='replace')
            raise HTTPException(
                status_code=500, 
                detail=f"Błąd uruchomienia agy (kod powrotu {process.returncode}): {error_msg}"
            )
            
        content = stdout.decode('utf-8', errors='replace')
        prompt_tokens = len(last_user_message) // 4
        completion_tokens = len(content) // 4
        
        return {
            "id": completion_id,
            "object": "chat.completion",
            "created": created_time,
            "model": request.model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": content
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens
            }
        }
