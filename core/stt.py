from deepgram import DeepgramClient, PrerecordedOptions
import base64

async def transcribe_audio(audio_base64: str, encoding: str = "mu-law", sample_rate: int = 8000) -> str:
    """
    Transcribe audio using Deepgram.
    audio_base64: base64 encoded audio
    """
    from config import DEEPGRAM_API_KEY
    
    client = DeepgramClient(api_key=DEEPGRAM_API_KEY)
    
    audio_data = base64.b64decode(audio_base64)
    
    options = PrerecordedOptions(
        model="nova-2",
        language="en",
    )
    
    response = client.listen.prerecorded.transcribe_file(
        {"buffer": audio_data},
        options
    )
    
    transcript = response.results.channels[0].alternatives[0].transcript
    return transcript if transcript else ""