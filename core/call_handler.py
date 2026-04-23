import logging
from urllib.parse import parse_qs

from fastapi import FastAPI, Request
from fastapi.responses import Response
from twilio.twiml.voice_response import VoiceResponse, Gather
from core.llm import get_llm_response

app = FastAPI()
logger = logging.getLogger("uvicorn.error")

# In-memory session store
sessions = {}


def _log_request(prefix: str, request: Request, form_data: dict | None = None) -> None:
    """Log Twilio webhook request details needed for debugging delivery issues."""
    safe_headers = {
        "user-agent": request.headers.get("user-agent"),
        "x-forwarded-for": request.headers.get("x-forwarded-for"),
        "x-forwarded-proto": request.headers.get("x-forwarded-proto"),
        "x-twilio-signature": request.headers.get("x-twilio-signature"),
    }
    message = (
        f"{prefix} method={request.method} url={request.url} "
        f"query={dict(request.query_params)} headers={safe_headers} form={form_data}"
    )
    logger.info(message)
    print(message)


async def _extract_form_data(request: Request) -> dict:
    """Parse Twilio's URL-encoded webhook payload without requiring python-multipart."""
    if request.method != "POST":
        return {}

    raw_body = (await request.body()).decode("utf-8", errors="ignore")
    parsed = parse_qs(raw_body, keep_blank_values=True)
    return {key: values[0] if values else "" for key, values in parsed.items()}


@app.api_route("/incoming-call", methods=["GET", "POST"])
async def incoming_call(request: Request):
    """Twilio hits this when a call comes in."""
    form_data = await _extract_form_data(request)
    _log_request("/incoming-call", request, form_data)

    call_sid = form_data.get("CallSid")
    if not call_sid:
        call_sid = f"unknown-{id(request)}"
    
    # Initialize session
    sessions[call_sid] = {"history": []}
    
    response = VoiceResponse()
    
    # Start gathering speech
    gather = Gather(
        num_digits=0,
        input="speech dtmf",
        action=f"/process-speech",
        method="POST",
        speech_timeout="auto",
        timeout=10,
        language="en-US"
    )
    gather.say("Hello! Welcome to your AI agent. How can I help you today?", voice="alice")
    response.append(gather)
    
    # Fallback if no input
    response.say("I didn't catch that. Please try again.", voice="alice")
    response.redirect("/incoming-call")
    
    return Response(content=str(response), media_type="application/xml")


@app.api_route("/process-speech", methods=["GET", "POST"])
async def process_speech(request: Request):
    """Process transcribed speech from Twilio."""
    form_data = await _extract_form_data(request)
    _log_request("/process-speech", request, form_data)

    call_sid = form_data.get("CallSid")
    user_speech = form_data.get("SpeechResult", "").strip()
    confidence = form_data.get("Confidence", "0")
    
    if not user_speech:
        response = VoiceResponse()
        response.say("Sorry, I didn't catch that.", voice="alice")
        response.redirect("/incoming-call")
        return Response(content=str(response), media_type="application/xml")
    
    print(f"[{call_sid}] User: '{user_speech}' (confidence: {confidence})")
    
    # Get or create session
    if call_sid not in sessions:
        sessions[call_sid] = {"history": []}
    
    session = sessions[call_sid]
    
    # Add to history and get LLM response
    session["history"].append({"role": "user", "content": user_speech})
    agent_response = get_llm_response(session["history"])
    session["history"].append({"role": "assistant", "content": agent_response})
    
    print(f"[{call_sid}] Agent: '{agent_response}'")
    
    # Build response
    response = VoiceResponse()
    gather = Gather(
        num_digits=0,
        input="speech dtmf",
        action="/process-speech",
        method="POST",
        speech_timeout="auto",
        timeout=10,
        language="en-US"
    )
    gather.say(agent_response, voice="alice")
    response.append(gather)
    
    # Final fallback
    response.say("Thank you for calling. Goodbye!", voice="alice")
    response.hangup()
    
    return Response(content=str(response), media_type="application/xml")


@app.get("/health")
async def health():
    return {"status": "ok", "active_sessions": len(sessions)}


@app.get("/twilio-test")
async def twilio_test_get(request: Request):
    """Simple endpoint to verify Twilio/ngrok can reach the app over GET."""
    _log_request("/twilio-test", request)
    return {
        "ok": True,
        "message": "Twilio/ngrok reachability test endpoint",
    }


@app.post("/twilio-test")
async def twilio_test_post(request: Request):
    """Simple endpoint to verify Twilio/ngrok can reach the app over POST."""
    form_data = await _extract_form_data(request)
    _log_request("/twilio-test", request, form_data)
    return {
        "ok": True,
        "received_form": form_data,
    }