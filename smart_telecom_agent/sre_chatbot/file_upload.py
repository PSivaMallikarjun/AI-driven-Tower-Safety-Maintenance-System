import os
from google.cloud import logging
import json
import yaml

logger = logging.Client().logger("sre-chatbot")


def process_uploaded_file(filepath: str) -> str:
    """
    Processes an uploaded file and extracts relevant information.

    Args:
        filepath: The path to the uploaded file.

    Returns:
        A string containing the extracted information, or an error message.
    """
    try:
        _, file_extension = os.path.splitext(filepath)
        file_extension = file_extension[1:].lower()  # Remove the leading "."

        with open(filepath, "r") as f:
            if file_extension in ("log", "txt", "conf"):
                content = f.read()
                if not content:
                    logger.log_text(f"Uploaded file {filepath} is empty.")
                    return "Uploaded file is empty."
                return content  # Read as plain text
            elif file_extension == "json":
                data = json.load(f)
                return json.dumps(data, indent=2)  # Read and format JSON
            elif file_extension == "yaml":
                data = yaml.safe_load(f)
                return yaml.dump(data, indent=2)  # Read and format YAML
            else:
                return "Unsupported file type"
    except Exception as e:
        logger.error(f"Error processing uploaded file: {e}")
        return f"Error processing file: {e}"
    finally:
        try:
            os.remove(filepath)  # Clean up the temporary file
            logger.info(f"Deleted temporary file: {filepath}")
        except OSError as e:
            logger.warning(f"Error deleting temporary file: {e}")
