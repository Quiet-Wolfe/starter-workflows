#!/usr/bin/env python3
"""
Ollama API Proxy - Translates Ollama API calls to other backends
Listens on port 11434 (Ollama's default) and forwards to your chosen embedding service
"""

from flask import Flask, request, jsonify, Response, stream_with_context
import requests
import os
import json
from datetime import datetime

app = Flask(__name__)

# Configuration
BACKEND_TYPE = os.getenv("BACKEND_TYPE", "lmstudio")  # Options: lmstudio, gemini, openai
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:1234")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")

@app.route('/api/tags', methods=['GET'])
def list_models():
    """Return list of available models (Ollama format)"""
    models = [
        {
            "name": EMBEDDING_MODEL,
            "model": EMBEDDING_MODEL,
            "modified_at": "2025-01-01T00:00:00Z",
            "size": 274301462,
            "digest": "fake_digest_embed",
            "details": {
                "format": "gguf",
                "family": "bert",
                "families": ["bert"],
                "parameter_size": "137M",
                "quantization_level": "F16"
            }
        }
    ]

    # If using LM Studio, fetch real models from the backend
    if BACKEND_TYPE == "lmstudio":
        try:
            response = requests.get(f"{BACKEND_URL}/v1/models", timeout=5)
            if response.status_code == 200:
                openai_models = response.json()

                # Convert OpenAI format to Ollama format
                for model in openai_models.get('data', []):
                    models.append({
                        "name": model['id'],
                        "model": model['id'],
                        "modified_at": "2025-01-01T00:00:00Z",
                        "size": 1000000000,  # Fake size
                        "digest": f"fake_digest_{model['id']}",
                        "details": {
                            "format": "gguf",
                            "family": "llama",
                            "families": ["llama"],
                            "parameter_size": "7B",
                            "quantization_level": "Q4_K_M"
                        }
                    })

                print(f"[OLLAMA PROXY] Fetched {len(openai_models.get('data', []))} models from LM Studio")
        except Exception as e:
            print(f"[WARN] Could not fetch models from LM Studio: {e}")

    return jsonify({"models": models})

@app.route('/api/embeddings', methods=['POST'])
def create_embeddings():
    """Handle embedding requests and forward to backend"""
    data = request.json
    prompt = data.get('prompt', '')
    model = data.get('model', EMBEDDING_MODEL)

    print(f"[OLLAMA PROXY] Embedding request for: {prompt[:50]}...")

    if BACKEND_TYPE == "lmstudio":
        return proxy_to_lmstudio(prompt, model)
    elif BACKEND_TYPE == "gemini":
        return proxy_to_gemini(prompt, model)
    elif BACKEND_TYPE == "openai":
        return proxy_to_openai(prompt, model)
    else:
        return jsonify({"error": "Unknown backend type"}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle Ollama chat requests and proxy to backend"""
    data = request.json
    model = data.get('model', 'llama2')
    messages = data.get('messages', [])
    stream = data.get('stream', False)

    print(f"[OLLAMA PROXY] Chat request - Model: {model}, Messages: {len(messages)}, Stream: {stream}")

    if BACKEND_TYPE == "lmstudio":
        return proxy_chat_to_lmstudio(model, messages, stream)
    else:
        # For non-LM Studio backends, return a basic response
        return jsonify({
            "model": model,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "message": {
                "role": "assistant",
                "content": "Chat is only fully supported with LM Studio backend. Please set BACKEND_TYPE=lmstudio"
            },
            "done": True
        })

@app.route('/api/generate', methods=['POST'])
def generate():
    """Handle generate requests (for LLM, not embeddings)"""
    data = request.json
    model = data.get('model', 'llama2')
    prompt = data.get('prompt', '')
    stream = data.get('stream', False)

    print(f"[OLLAMA PROXY] Generate request - Model: {model}, Stream: {stream}")

    if BACKEND_TYPE == "lmstudio":
        # Convert to chat format and proxy
        messages = [{"role": "user", "content": prompt}]
        return proxy_chat_to_lmstudio(model, messages, stream)
    else:
        return jsonify({
            "model": model,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "response": "Generation is only fully supported with LM Studio backend.",
            "done": True
        })

@app.route('/api/show', methods=['POST'])
def show_model():
    """Show model information"""
    data = request.json
    model_name = data.get('name', EMBEDDING_MODEL)

    return jsonify({
        "modelfile": "# Fake modelfile",
        "parameters": "",
        "template": "",
        "details": {
            "format": "gguf",
            "family": "bert",
            "families": ["bert"],
            "parameter_size": "137M",
            "quantization_level": "F16"
        }
    })

@app.route('/api/pull', methods=['POST'])
def pull_model():
    """Handle model pull requests"""
    data = request.json
    model_name = data.get('name', EMBEDDING_MODEL)

    print(f"[OLLAMA PROXY] Model pull requested: {model_name}")

    return jsonify({
        "status": "success"
    })

@app.route('/api/ps', methods=['GET'])
def list_running():
    """List running models"""
    return jsonify({
        "models": [
            {
                "name": EMBEDDING_MODEL,
                "model": EMBEDDING_MODEL,
                "size": 274301462,
                "digest": "fake_digest",
                "expires_at": "2025-12-31T00:00:00Z"
            }
        ]
    })

@app.route('/api/version', methods=['GET'])
def version():
    """Return Ollama version"""
    return jsonify({
        "version": "0.1.0-proxy"
    })

@app.route('/api/ping', methods=['GET', 'POST'])
def ping():
    """Health check for Ollama"""
    return jsonify({"status": "ok"})

@app.route('/', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "ok",
        "message": "Ollama API Proxy is running",
        "backend": BACKEND_TYPE,
        "embedding_model": EMBEDDING_MODEL
    })

# Catch-all for any other Ollama API endpoints
@app.route('/api/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def catch_all(path):
    """Catch all other API requests and log them"""
    print(f"[OLLAMA PROXY] Unhandled endpoint: /api/{path}")
    print(f"[OLLAMA PROXY] Method: {request.method}")
    print(f"[OLLAMA PROXY] Body: {request.get_json(silent=True)}")

    # Return a minimal valid Ollama response instead of error
    return jsonify({
        "model": "proxy",
        "created_at": datetime.utcnow().isoformat() + "Z",
        "response": f"Endpoint /api/{path} not fully implemented in proxy",
        "done": True
    })

# OpenAI-compatible endpoints (for passthrough to LM Studio)
@app.route('/v1/models', methods=['GET'])
def openai_list_models():
    """OpenAI-compatible models list"""
    return jsonify({
        "object": "list",
        "data": [
            {
                "id": EMBEDDING_MODEL,
                "object": "model",
                "created": 1686935002,
                "owned_by": "proxy"
            }
        ]
    })

@app.route('/v1/embeddings', methods=['POST'])
def openai_embeddings():
    """OpenAI-compatible embeddings endpoint"""
    data = request.json
    input_text = data.get('input', '')
    model = data.get('model', EMBEDDING_MODEL)

    # If input is a list, take the first element
    if isinstance(input_text, list):
        input_text = input_text[0] if input_text else ''

    print(f"[OLLAMA PROXY] OpenAI-style embedding request: {input_text[:50]}...")

    # Forward to backend
    if BACKEND_TYPE == "lmstudio":
        result = proxy_to_lmstudio(input_text, model)
    elif BACKEND_TYPE == "gemini":
        result = proxy_to_gemini(input_text, model)
    elif BACKEND_TYPE == "openai":
        result = proxy_to_openai(input_text, model)
    else:
        return jsonify({"error": "Unknown backend type"}), 500

    # If we got an Ollama-format response, convert to OpenAI format
    if result.status_code == 200:
        ollama_data = result.get_json()
        if 'embedding' in ollama_data:
            return jsonify({
                "object": "list",
                "data": [
                    {
                        "object": "embedding",
                        "embedding": ollama_data['embedding'],
                        "index": 0
                    }
                ],
                "model": model,
                "usage": {
                    "prompt_tokens": len(input_text.split()),
                    "total_tokens": len(input_text.split())
                }
            })

    return result

@app.route('/v1/chat/completions', methods=['POST'])
def openai_chat():
    """OpenAI-compatible chat completions (passthrough to backend LLM)"""
    data = request.json

    print(f"[OLLAMA PROXY] Chat completion request (passthrough mode)")

    # If using LM Studio, just proxy it through
    if BACKEND_TYPE == "lmstudio":
        try:
            response = requests.post(
                f"{BACKEND_URL}/v1/chat/completions",
                json=data,
                timeout=120
            )
            return jsonify(response.json()), response.status_code
        except Exception as e:
            print(f"[ERROR] LM Studio passthrough failed: {e}")
            return jsonify({"error": str(e)}), 500
    else:
        return jsonify({
            "error": "Chat completions not supported in this backend mode",
            "message": "Use BACKEND_TYPE=lmstudio for chat passthrough"
        }), 501

@app.route('/v1/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def openai_catch_all(path):
    """Catch-all for OpenAI v1 endpoints"""
    print(f"[OLLAMA PROXY] Unhandled OpenAI endpoint: /v1/{path}")
    print(f"[OLLAMA PROXY] Method: {request.method}")

    # Try to passthrough to backend if it's LM Studio
    if BACKEND_TYPE == "lmstudio":
        try:
            url = f"{BACKEND_URL}/v1/{path}"
            response = requests.request(
                method=request.method,
                url=url,
                json=request.get_json(silent=True),
                headers=dict(request.headers),
                timeout=30
            )
            return jsonify(response.json()), response.status_code
        except Exception as e:
            print(f"[ERROR] Passthrough failed: {e}")
            return jsonify({"error": str(e)}), 500

    return jsonify({
        "error": f"Endpoint /v1/{path} not implemented",
        "message": "Use LM Studio backend for full OpenAI compatibility"
    }), 501

def proxy_chat_to_lmstudio(model, messages, stream=False):
    """Proxy chat requests to LM Studio and convert response format"""
    try:
        # Make request to LM Studio's OpenAI-compatible endpoint
        response = requests.post(
            f"{BACKEND_URL}/v1/chat/completions",
            json={
                "model": model,
                "messages": messages,
                "stream": stream
            },
            stream=stream,
            timeout=120
        )

        if response.status_code != 200:
            print(f"[ERROR] LM Studio returned {response.status_code}: {response.text}")
            return jsonify({
                "model": model,
                "created_at": datetime.utcnow().isoformat() + "Z",
                "message": {
                    "role": "assistant",
                    "content": f"Backend error: {response.status_code}"
                },
                "done": True
            }), response.status_code

        if stream:
            # Handle streaming response
            def generate():
                try:
                    for line in response.iter_lines():
                        if line:
                            line_str = line.decode('utf-8')
                            if line_str.startswith('data: '):
                                data_str = line_str[6:]
                                if data_str == '[DONE]':
                                    # Send final done message
                                    yield json.dumps({
                                        "model": model,
                                        "created_at": datetime.utcnow().isoformat() + "Z",
                                        "message": {
                                            "role": "assistant",
                                            "content": ""
                                        },
                                        "done": True
                                    }) + '\n'
                                    break
                                else:
                                    try:
                                        chunk = json.loads(data_str)
                                        delta = chunk.get('choices', [{}])[0].get('delta', {})
                                        content = delta.get('content', '')

                                        if content:
                                            # Convert to Ollama format
                                            ollama_chunk = {
                                                "model": model,
                                                "created_at": datetime.utcnow().isoformat() + "Z",
                                                "message": {
                                                    "role": "assistant",
                                                    "content": content
                                                },
                                                "done": False
                                            }
                                            yield json.dumps(ollama_chunk) + '\n'
                                    except json.JSONDecodeError:
                                        continue
                except Exception as e:
                    print(f"[ERROR] Stream processing error: {e}")
                    yield json.dumps({
                        "model": model,
                        "created_at": datetime.utcnow().isoformat() + "Z",
                        "message": {
                            "role": "assistant",
                            "content": f"Error: {str(e)}"
                        },
                        "done": True
                    }) + '\n'

            return Response(stream_with_context(generate()), mimetype='application/x-ndjson')
        else:
            # Handle non-streaming response
            openai_data = response.json()
            message_content = openai_data.get('choices', [{}])[0].get('message', {}).get('content', '')

            # Convert to Ollama format
            ollama_response = {
                "model": model,
                "created_at": datetime.utcnow().isoformat() + "Z",
                "message": {
                    "role": "assistant",
                    "content": message_content
                },
                "done": True,
                "total_duration": 0,
                "load_duration": 0,
                "prompt_eval_count": 0,
                "eval_count": 0
            }

            return jsonify(ollama_response)

    except Exception as e:
        print(f"[ERROR] LM Studio chat request failed: {e}")
        return jsonify({
            "model": model,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "message": {
                "role": "assistant",
                "content": f"Error: {str(e)}"
            },
            "done": True
        }), 500

def proxy_to_lmstudio(prompt, model):
    """Forward to LM Studio's OpenAI-compatible API"""
    try:
        response = requests.post(
            f"{BACKEND_URL}/v1/embeddings",
            json={
                "input": prompt,
                "model": model
            },
            timeout=30
        )

        if response.status_code == 200:
            openai_data = response.json()
            # Convert OpenAI format to Ollama format
            embedding = openai_data['data'][0]['embedding']

            return jsonify({
                "embedding": embedding
            })
        else:
            print(f"[ERROR] LM Studio returned {response.status_code}: {response.text}")
            return jsonify({"error": "Backend error"}), 500

    except Exception as e:
        print(f"[ERROR] LM Studio request failed: {e}")
        return jsonify({"error": str(e)}), 500

def proxy_to_gemini(prompt, model):
    """Forward to Google Gemini's embedding API"""
    if not GEMINI_API_KEY:
        return jsonify({"error": "GEMINI_API_KEY not set"}), 500

    try:
        # Gemini uses text-embedding-004 model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={GEMINI_API_KEY}"

        response = requests.post(
            url,
            json={
                "model": "models/text-embedding-004",
                "content": {
                    "parts": [{
                        "text": prompt
                    }]
                }
            },
            timeout=30
        )

        if response.status_code == 200:
            gemini_data = response.json()
            embedding = gemini_data['embedding']['values']

            return jsonify({
                "embedding": embedding
            })
        else:
            print(f"[ERROR] Gemini returned {response.status_code}: {response.text}")
            return jsonify({"error": "Backend error"}), 500

    except Exception as e:
        print(f"[ERROR] Gemini request failed: {e}")
        return jsonify({"error": str(e)}), 500

def proxy_to_openai(prompt, model):
    """Forward to OpenAI's embedding API"""
    openai_key = os.getenv("OPENAI_API_KEY", "")
    if not openai_key:
        return jsonify({"error": "OPENAI_API_KEY not set"}), 500

    try:
        response = requests.post(
            "http://localhost:1234/v1/embeddings",
            headers={
                "Authorization": f"Bearer Nonya",
                "Content-Type": "application/json"
            },
            json={
                "input": prompt,
                "model": "embeddinggemma-300m"  # or text-embedding-ada-002
            },
            timeout=30
        )

        if response.status_code == 200:
            openai_data = response.json()
            embedding = openai_data['data'][0]['embedding']

            return jsonify({
                "embedding": embedding
            })
        else:
            print(f"[ERROR] LM Studio returned {response.status_code}: {response.text}")
            return jsonify({"error": "Backend error"}), 500

    except Exception as e:
        print(f"[ERROR] OpenAI request failed: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print(f"""
╔═══════════════════════════════════════════════╗
║         Ollama API Proxy Server              ║
╚═══════════════════════════════════════════════╝

Backend: {BACKEND_TYPE}
Backend URL: {BACKEND_URL}
Embedding Model: {EMBEDDING_MODEL}
Listening on: http://localhost:11434

Ready to proxy Ollama API calls (chat + embeddings)!
    """)

    app.run(host='0.0.0.0', port=11434, debug=False)
