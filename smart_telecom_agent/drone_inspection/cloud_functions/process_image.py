import os
import functions_framework
from google.cloud import storage
from google.cloud import aiplatform
import base64
import json
import logging

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# GCP Project and Region (set these as environment variables)
PROJECT_ID = os.environ.get("PROJECT_ID")
REGION = os.environ.get("REGION")
ENDPOINT_ID = os.environ.get("ENDPOINT_ID")  # Vertex AI endpoint ID
BUCKET_NAME = os.environ.get("BUCKET_NAME") # GCS bucket name.

# Ensure the required environment variables are set.
if not PROJECT_ID:
    raise ValueError("PROJECT_ID environment variable must be set.")
if not REGION:
    raise ValueError("REGION environment variable must be set.")
if not ENDPOINT_ID:
    raise ValueError("ENDPOINT_ID environment variable must be set.")
if not BUCKET_NAME:
    raise ValueError("BUCKET_NAME environment variable must be set.")

# Initialize Vertex AI
aiplatform.init(project=PROJECT_ID, location=REGION)

def analyze_image(image_content: bytes) -> dict:
    """
    Analyzes an image using a deployed Vertex AI model.

    Args:
        image_content: The byte content of the image.

    Returns:
        The prediction result from the Vertex AI model.
    """
    endpoint = aiplatform.Endpoint(endpoint_name=ENDPOINT_ID)
    encoded_image = base64.b64encode(image_content).decode("utf-8")
    instances = [{"image": {"b64": encoded_image}}]  # Adjust based on your model's input
    try:
        prediction = endpoint.predict(instances=instances).predictions
        return prediction
    except Exception as e:
        logger.error(f"Error during prediction: {e}")
        return None

def process_image(file_data: dict, context: dict) -> None:
    """
    Cloud Function triggered by a change to a Cloud Storage bucket.
    This function analyzes the uploaded image and stores the prediction
    in the bucket as a JSON file.

    Args:
        file_data (dict): The Cloud Storage file metadata.
        context (google.cloud.functions_v1.context.Context): The event metadata.
    """
    logger.info(f"File: {file_data['name']}, Event ID: {context.event_id}")

    if file_data.get("metageneration") == "1":
        # This is the initial creation of the file.
        # We only want to process new images.
        logger.info("Processing new image...")
        bucket_name = file_data["bucket"]
        file_name = file_data["name"]

        # Download the image from Cloud Storage
        storage_client = storage.Client()
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(file_name)
        image_content = blob.download_as_bytes()

        # Analyze the image using Vertex AI
        predictions = analyze_image(image_content)

        if predictions:
            # Store the predictions as a JSON file in the same bucket
            predictions_filename = f"{os.path.splitext(file_name)[0]}_predictions.json"
            predictions_blob = bucket.blob(predictions_filename)
            predictions_json = json.dumps(predictions, indent=2)
            predictions_blob.upload_from_string(predictions_json, content_type="application/json")
            logger.info(f"Predictions stored in gs://{bucket_name}/{predictions_filename}")
        else:
            logger.warning("No predictions obtained from Vertex AI.")
    else:
        logger.info("File change is not initial creation, ignoring.")



@functions_framework.cloud_event
def main(cloud_event: dict) -> None:
    """
    Entry point for the Cloud Function.  This function wraps the process_image
    function to handle the Cloud Event payload.
    Args:
        cloud_event: The full Cloud Event payload.
    """
    logger.info(f"Cloud Event: {cloud_event}") # Log the entire cloud event
    file_data = cloud_event.data
    context = cloud_event.context

    process_image(file_data, context)
