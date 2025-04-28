import speech_recognition as sr
from google.cloud import logging
import io

logger = logging.Client().logger("sre-chatbot")

def process_voice_input(audio_file) -> str:
    """
    Processes voice input from an audio file using Google Speech Recognition.

    Args:
        audio_file: The audio file object (from Flask request.files).

    Returns:
        The transcribed text, or None on error.
    """
    r = sr.Recognizer()
    try:
        # Read the audio file content.
        audio_data = audio_file.read()
        if not audio_data:
            logger.log_text("Empty audio data received in voice input.")
            return None
        audio = sr.AudioData(audio_data, sample_rate=44100, sample_width=2)  # Adjust sample rate/width if needed

        text = r.recognize_google(audio)  # Use Google Speech Recognition
        logger.log_text(f"Transcribed audio: {text}")
        return text
    except sr.UnknownValueError:
        logger.log_text("Google Speech Recognition could not understand audio")
        return None
    except sr.RequestError as e:
        logger.log_text(f"Could not request results from Google Speech Recognition service; {e}")
        return None
    except Exception as e:
        logger.error(f"Error processing voice input: {e}")
        return None
