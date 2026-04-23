import io
import base64
from gtts import gTTS

# pip install gtts

def text_to_audio_base64(text: str) -> str:
    """Convert text to base64 encoded MP3 audio."""
    tts = gTTS(text=text, lang='en', slow=False)
    audio_buffer = io.BytesIO()
    tts.write_to_fp(audio_buffer)
    audio_buffer.seek(0)
    return base64.b64encode(audio_buffer.read()).decode('utf-8')

def text_to_mulaw_base64(text: str) -> str:
    """
    Twilio Media Streams expect 8kHz mulaw audio.
    gTTS gives MP3 — for now we use TwiML <Say> instead of streaming audio back.
    This function is a placeholder for Phase 2 when we do real audio streaming.
    """
    pass