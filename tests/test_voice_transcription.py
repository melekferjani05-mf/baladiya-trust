
import pytest
from unittest.mock import Mock
from groq import GroqError

from agent.skills.voice_transcription import VoiceTranscriber
from agent.skills.darja_proposal_clusterer import DarjaProposalClustererSkill


@pytest.fixture
def transcriber():
    return VoiceTranscriber()


@pytest.fixture
def audio_file(tmp_path):
    path = tmp_path / "test_audio.m4a"
    path.write_bytes(b"simulated audio content")
    return path


@pytest.fixture
def client():
    mock_client = Mock()

    mock_client.audio.transcriptions.create.return_value.text = (
        "Fama barcha 7ofrat fel kayes"
    )

    return mock_client


def test_successful_transcription(transcriber, audio_file, client):
    result = transcriber.transcribe(str(audio_file), client=client)

    assert result["transcribed_text"] == (
        "Fama barcha 7ofrat fel kayes"
    )
    assert result["model"] == "whisper-large-v3"
    assert result["transcription_method"] == "GROQ_WHISPER"
    assert result["requires_human_review"] is True


def test_missing_audio_file(transcriber, tmp_path):
    with pytest.raises(FileNotFoundError):
        transcriber.transcribe(str(tmp_path / "missing.m4a"))


def test_unsupported_format(transcriber, tmp_path):
    path = tmp_path / "document.txt"
    path.write_text("Not an audio file")

    with pytest.raises(ValueError):
        transcriber.transcribe(str(path))


def test_empty_audio_file(transcriber, tmp_path):
    path = tmp_path / "empty.m4a"
    path.touch()

    with pytest.raises(ValueError):
        transcriber.transcribe(str(path))


def test_audio_file_too_large(transcriber, tmp_path):
    path = tmp_path / "large.m4a"

    with path.open("wb") as file:
        file.truncate(26 * 1024 * 1024)

    with pytest.raises(ValueError):
        transcriber.transcribe(str(path))


def test_no_speech_detected(transcriber, audio_file, client):
    client.audio.transcriptions.create.return_value.text = " "

    with pytest.raises(ValueError):
        transcriber.transcribe(str(audio_file), client=client)


def test_api_unavailable(transcriber, audio_file, client):
    client.audio.transcriptions.create.side_effect = (
        GroqError("API unavailable")
    )

    with pytest.raises(GroqError):
        transcriber.transcribe(str(audio_file), client=client)


def test_voice_to_proposal(transcriber, audio_file, client):
    audio = transcriber.transcribe(
        str(audio_file), client=client
    )

    choice = Mock()
    choice.message.content = (
        '{"category": "ROADS", '
        '"summary_fr": "Réparation des nids-de-poule", '
        '"intent": "ROAD_REPAIR"}'
    )

    client.chat.completions.create.return_value.choices = [
        choice
    ]

    result = DarjaProposalClustererSkill().execute_semantic(
        audio["transcribed_text"],
        client=client
    )

    assert result["category"] == "ROADS"
    assert result["analysis_method"] == "GROQ_LLM"
    assert result["fallback_used"] is False

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
