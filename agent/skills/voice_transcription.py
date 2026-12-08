
from dataclasses import dataclass
from pathlib import Path

from groq import Groq


@dataclass
class VoiceTranscriber:

    model: str = "whisper-large-v3"

    def transcribe(self, audio_path: str, client=None) -> dict:

        path = Path(audio_path)

        if not path.is_file():
            raise FileNotFoundError("Audio file not found")

        supported_formats = {
            ".wav", ".mp3", ".m4a",
            ".ogg", ".flac", ".webm"
        }

        if path.suffix.lower() not in supported_formats:
            raise ValueError("Unsupported audio format")

        if path.stat().st_size == 0:
            raise ValueError("Audio file is empty")

        if path.stat().st_size > 25 * 1024 * 1024:
            raise ValueError("Audio file exceeds 25 MB")

        if client is None:
            client = Groq(timeout=60.0, max_retries=1)

        with path.open("rb") as audio_file:

            transcription = client.audio.transcriptions.create(
                file=audio_file,
                model=self.model,
                language="ar",
                temperature=0,
                response_format="json"
            )

        text = transcription.text.strip()

        if not text:
            raise ValueError("No speech detected")

        return {
            "filename": path.name,
            "transcribed_text": text,
            "language": "ar",
            "model": self.model,
            "transcription_method": "GROQ_WHISPER",
            "requires_human_review": True
        }

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
