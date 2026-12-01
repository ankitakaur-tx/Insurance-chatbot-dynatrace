import uuid
import httpx
import jwt as pyjwt
from jwt import PyJWKClient
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.trace import SpanKind

from .config import settings
from .tracing import tracer
from .auth import _USERS, hash_password, verify_password, create_token, current_user
from .schemas import SignupRequest, SigninRequest, ChatRequest
from .insurance import retrieve

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:9988"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

@app.get("/health")
def health():
    return {"status": "ok", "service": "insurance-chatbot-api"}

@app.post("/api/auth/signup")
def signup(body: SignupRequest):
    email = body.email.lower()
    if email in _USERS:
        raise HTTPException(409, "An account with this email already exists")
    _USERS[email] = {"name": body.name, "password": hash_password(body.password)}
    return {"access_token": create_token(email, {"name": body.name}), "token_type": "bearer", "user": {"name": body.name, "email": email}}

@app.post("/api/auth/signin")
def signin(body: SigninRequest):
    user = _USERS.get(body.email.lower())
    if not user or not verify_password(body.password, user["password"]):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_token(body.email.lower(), {"name": user["name"]}), "token_type": "bearer", "user": {"name": user["name"], "email": body.email.lower()}}

@app.post("/api/auth/sso/exchange")
def sso_exchange(authorization: str | None = Header(default=None)):
    if not settings.entra_tenant_id or not settings.entra_client_id:
        raise HTTPException(503, "Microsoft Entra SSO is not configured. Set ENTRA_TENANT_ID and ENTRA_CLIENT_ID.")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Microsoft access token is required")
    microsoft_token = authorization.split(" ", 1)[1]
    issuer = f"https://login.microsoftonline.com/{settings.entra_tenant_id}/v2.0"
    jwks_uri = f"https://login.microsoftonline.com/{settings.entra_tenant_id}/discovery/v2.0/keys"
    try:
        signing_key = PyJWKClient(jwks_uri).get_signing_key_from_jwt(microsoft_token)
        claims = pyjwt.decode(
            microsoft_token, signing_key.key, algorithms=["RS256"],
            audience=settings.entra_client_id, issuer=issuer
        )
        email = (claims.get("preferred_username") or claims.get("email") or claims.get("oid") or "").lower()
        if not email:
            raise ValueError("No user identity claim")
        name = claims.get("name", email)
        return {"access_token": create_token(email, {"name": name}), "token_type": "bearer", "user": {"name": name, "email": email}}
    except Exception as exc:
        raise HTTPException(401, f"Microsoft token validation failed: {str(exc)}")

@app.get("/api/me")
def me(user=Depends(current_user)):
    return user

SYSTEM_PROMPT = (
    "You are a helpful health-insurance information assistant. Answer only from the supplied synthetic policy context. "
    "Do not invent coverage, amounts, approvals, or policy-specific facts. If details are missing, say the policy schedule "
    "must be checked. Explain that this is general information, not a coverage decision.\n\n"
    "Policy context:\n{context}"
)

def _ask_claude(system: str, question: str) -> str:
    with tracer.start_as_current_span(f"chat {settings.claude_model}", kind=SpanKind.CLIENT) as span:
        span.set_attributes({
            "gen_ai.operation.name": "chat",
            "gen_ai.system": "anthropic",
            "gen_ai.request.model": settings.claude_model,
            "gen_ai.request.max_tokens": 1024,
            "gen_ai.request.temperature": 0,
            "gen_ai.prompt.0.role": "system",
            "gen_ai.prompt.0.content": system,
            "gen_ai.prompt.1.role": "user",
            "gen_ai.prompt.1.content": question,
        })
        response = httpx.post(
            settings.claude_base_url,
            headers={"x-api-key": settings.claude_api_key, "anthropic-version": "2023-06-01"},
            json={"model": settings.claude_model, "max_tokens": 1024, "temperature": 0, "system": system,
                  "messages": [{"role": "user", "content": question}]},
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        answer = "".join(b["text"] for b in data["content"] if b["type"] == "text")
        usage = data.get("usage", {})
        span.set_attributes({
            "gen_ai.response.model": data.get("model", settings.claude_model),
            "gen_ai.response.finish_reasons": [data.get("stop_reason") or "unknown"],
            "gen_ai.usage.input_tokens": usage.get("input_tokens", 0),
            "gen_ai.usage.output_tokens": usage.get("output_tokens", 0),
            "gen_ai.completion.0.role": "assistant",
            "gen_ai.completion.0.content": answer,
        })
        return answer

def _build_answer(question: str, docs: list[dict]) -> str:
    system = SYSTEM_PROMPT.format(context="\n".join(f"- {d['text']}" for d in docs))
    if settings.claude_api_key:
        return _ask_claude(system, question)
    return ("DEMO RESPONSE (no model API key configured): Based on the sample policy information, "
            + " ".join(d["text"] for d in docs)
            + " Please check the actual policy schedule and wording for confirmation.")

@app.post("/api/chat")
def chat(body: ChatRequest, user=Depends(current_user)):
    conversation_id = body.conversation_id or str(uuid.uuid4())
    with tracer.start_as_current_span("insurance_chat", kind=SpanKind.SERVER) as span:
        # Filter by gen_ai.conversation.id in Dynatrace to see one conversation's turns.
        span.set_attributes({"user.email": user["email"], "gen_ai.conversation.id": conversation_id,
                             "chat.question": body.question})
        docs = retrieve(body.question)
        result = {"answer": _build_answer(body.question, docs), "docs": docs}
        span.set_attribute("chat.answer", result["answer"])
    return {
        "answer": result["answer"],
        "conversation_id": conversation_id,
        "retrieved_documents": [{"topic": d["topic"], "text": d["text"]} for d in result["docs"]],
    }
