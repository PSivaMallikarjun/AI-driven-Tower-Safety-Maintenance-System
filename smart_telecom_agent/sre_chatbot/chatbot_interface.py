from fastapi import FastAPI, Request, File, UploadFile, Form
from fastapi.responses import JSONResponse
import dialogflow_v2 as dialogflow
import os
from google.cloud import logging
import google.auth
from google.auth.transport.requests import Request
from .gemini_integration import augment_dialogflow_response  # Import Gemini integration
from .voice_integration import process_voice_input  # Import voice processing
from .file_upload import process_uploaded_file  # Import file upload handling
from typing import Optional
import io

# Initialize FastAPI and logging
app = FastAPI()
logger = logging.Client().logger("sre-chatbot")

# Get GCP project ID.
try:
    _, PROJECT_ID = google.auth.default()
except google.auth.exceptions.DefaultCredentialsError as e:
    logger.log_text(f"Error: {e}")
    PROJECT_ID = os.environ.get("GCP_PROJECT")  # Fallback to environment variable
    if not PROJECT_ID:
        logger.log_text(
            "Error: Could not determine GCP project ID.  Set GOOGLE_APPLICATION_CREDENTIALS or GCP_PROJECT."
        )
        raise

DIALOGFLOW_SESSION_ID = "my-session-id"  # Consider generating unique session IDs
UPLOAD_FOLDER = "/tmp"  # Use a temporary directory. Consider making this configurable.
ALLOWED_EXTENSIONS = {"log", "txt", "conf", "yaml", "json"}  # Define allowed file types


def detect_intent_text(text: str, language_code: str = "en-US"):
    """
    Detects the intent of user text using Dialogflow.

    Args:
        text: The text input from the user.
        language_code: The language code of the text.

    Returns:
        The Dialogflow result.
    """
    session_client = dialogflow.SessionsClient()
    session = session_client.session_path(PROJECT_ID, DIALOGFLOW_SESSION_ID)
    text_input = dialogflow.TextInput(text=text, language_code=language_code)
    query_input = dialogflow.QueryInput(text=text_input)

    try:
        response = session_client.detect_intent(
            session=session, query_input=query_input
        )
        return response.query_result
    except Exception as e:
        logger.log_text(f"Error during Dialogflow interaction: {e}")
        return None


def allowed_file(filename: str):
    """Checks if the file extension is allowed."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS



@app.post("/api/chat")
async def chat(
    request: Request,
    message: Optional[str] = Form(None),
    audio: Optional[UploadFile] = File(None),
    file: Optional[UploadFile] = File(None),
):
    """
    Endpoint for the chatbot. Handles user input (text, voice, or file) and returns
    the chatbot response.
    """
    try:
        user_message = ""  # Initialize user_message
        if audio:  # Handle voice input
            audio_content = await audio.read()
            if not audio_content:
                return JSONResponse(
                    {"response": "Empty audio file provided."}, status_code=400
                )
            user_message = process_voice_input(io.BytesIO(audio_content))  # Pass BytesIO object
            if not user_message:
                return JSONResponse(
                    {"response": "Sorry, I could not understand your audio."}, status_code=400
                )
            logger.log_text(f"User voice message: {user_message}")
        elif message:  # Handle text input
            user_message = message.strip()
            if not user_message:
                return JSONResponse(
                    {"response": "Empty text message provided."}, status_code=400
                )
            logger.log_text(f"User text message: {user_message}")
        elif file:  # Handle file uploads
            if allowed_file(file.filename):
                filename = file.filename
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                with open(filepath, "wb") as f:
                    content = await file.read()
                    if not content:
                        return JSONResponse(
                            {"response": "Empty file uploaded."}, status_code=400
                        )
                    f.write(content)

                file_analysis_result = process_uploaded_file(filepath)  # process file
                user_message = (
                    f"The user uploaded the file {filename}.  The file contains: {file_analysis_result}"  # add file content to prompt
                )
                logger.log_text(f"User file upload: {filename}")
            else:
                return JSONResponse(
                    {"response": "Invalid file type. Please upload a log, txt, conf, yaml, or json file."},
                    status_code=400,
                )
        else:
            return JSONResponse({"response": "No message, audio, or file provided."}, status_code=400)

        dialogflow_result = detect_intent_text(user_message)
        if dialogflow_result:
            response_text = dialogflow_result.fulfillment_text
            logger.log_text(f"Dialogflow response: {response_text}")
            # Integrate with Gemini to augment the response if necessary
            augmented_response = augment_dialogflow_response(
                response_text, user_message
            )
            return JSONResponse({"response": augmented_response})
        else:
            return JSONResponse(
                {"response": "Sorry, I could not process your request."}, status_code=500
            )
    except Exception as e:
        logger.log_text(f"Error processing request: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)
