# Ollama API Proxy

A Flask-based proxy that translates Ollama API calls to other backend services (LM Studio, Gemini, OpenAI).

## Features

- **Full Chat Support**: Implements `/api/chat` endpoint for Ollama chat requests
- **Embedding Support**: Handles `/api/embeddings` for embedding generation
- **Multiple Backends**: Supports LM Studio, Google Gemini, and OpenAI
- **Format Conversion**: Automatically converts between Ollama and OpenAI API formats
- **Streaming Support**: Handles both streaming and non-streaming chat responses
- **Model Discovery**: Fetches available models from LM Studio backend

## Recent Fixes

Fixed the following issues for Minecraft mod compatibility (ollama4j):

1. **Implemented `/api/chat` endpoint**: Previously returned 501 error, now properly proxies to backend
2. **Added proper response format**: Converts OpenAI responses to Ollama format expected by ollama4j
3. **Better error handling**: Returns valid Ollama-format responses instead of generic errors
4. **Streaming support**: Handles both streaming and non-streaming chat requests

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Set environment variables to configure the proxy:

```bash
# Backend type (lmstudio, gemini, or openai)
export BACKEND_TYPE=lmstudio

# Backend URL (for LM Studio)
export BACKEND_URL=http://localhost:1234

# Embedding model name
export EMBEDDING_MODEL=nomic-embed-text

# API keys (if using Gemini or OpenAI)
export GEMINI_API_KEY=your_key_here
export OPENAI_API_KEY=your_key_here
```

## Usage

Start the proxy:

```bash
python3 ollama-proxy.py
```

The proxy will listen on `http://localhost:11434` (Ollama's default port).

### For Minecraft Mods (ollama4j)

The proxy now fully supports the ollama4j library used by Minecraft mods. Configure your mod to use:

```
Ollama URL: http://localhost:11434
Model: (any model name from LM Studio)
```

## Supported Endpoints

### Ollama API Endpoints
- `GET /api/tags` - List available models
- `POST /api/chat` - Chat completions (NEW - fixed for ollama4j)
- `POST /api/generate` - Text generation
- `POST /api/embeddings` - Create embeddings
- `POST /api/show` - Show model info
- `POST /api/pull` - Pull model (mock)
- `GET /api/ps` - List running models
- `GET /api/version` - Get version
- `GET|POST /api/ping` - Health check

### OpenAI-Compatible Endpoints
- `GET /v1/models` - List models
- `POST /v1/embeddings` - Create embeddings
- `POST /v1/chat/completions` - Chat completions (passthrough)

## How It Works

1. **Receives Ollama API request** from client (e.g., Minecraft mod)
2. **Converts to backend format** (OpenAI format for LM Studio)
3. **Sends to backend** (LM Studio, Gemini, or OpenAI)
4. **Converts response back** to Ollama format
5. **Returns to client** in expected Ollama format

## Troubleshooting

### Minecraft Mod Returns 501 Error
This was caused by missing `/api/chat` endpoint. Now fixed in current version.

### JSON Parsing Errors
The proxy now returns proper Ollama-format responses without unexpected `error` fields.

### Backend Connection Issues
Check that your backend (LM Studio) is running and accessible at the configured URL.

### Model Not Found
Ensure the model name in your Minecraft mod config matches one from `/api/tags`.

## Example Chat Request

```bash
curl -X POST http://localhost:11434/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama2",
    "messages": [
      {"role": "user", "content": "Hello!"}
    ],
    "stream": false
  }'
```

Response:
```json
{
  "model": "llama2",
  "created_at": "2025-01-01T00:00:00Z",
  "message": {
    "role": "assistant",
    "content": "Hello! How can I help you?"
  },
  "done": true
}
```

## License

MIT License - feel free to modify and distribute.
