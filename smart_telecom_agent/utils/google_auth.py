import google.auth
from google.auth.transport.requests import Request
from google.oauth2 import credentials
import os
from google.cloud import logging

def get_gcp_credentials():
    """
    Retrieves Google Cloud credentials.

    This function attempts to obtain credentials in the following order:
    1.  From the GOOGLE_APPLICATION_CREDENTIALS environment variable.
    2.  From the default credentials provided by the environment
        (e.g., when running on Google Compute Engine, Google Kubernetes Engine,
        or when the gcloud CLI is configured).

    Returns:
        google.oauth2.credentials.Credentials: The obtained credentials.

    Raises:
        google.auth.exceptions.DefaultCredentialsError: If no credentials
        can be obtained.
    """
    logger = logging.Client().logger("google_auth")
    try:
        # Attempt to get credentials from the environment.  This will check
        # the GOOGLE_APPLICATION_CREDENTIALS environment variable, and if
        # not set, will try to get credentials from the default
        # application environment.
        creds, project_id = google.auth.default()

        # If the credentials have expired, refresh them.
        if creds.expired:
            creds.refresh(Request())
        logger.log_text("Successfully obtained Google Cloud credentials.")
        return creds
    except google.auth.exceptions.DefaultCredentialsError as e:
        logger.log_text(f"Error obtaining Google Cloud credentials: {e}")
        raise  # Re-raise the exception to be handled by the caller

def get_gcp_project_id():
    """
    Retrieves the Google Cloud Project ID.

    This function attempts to get the project ID in the following order:
    1. From the credentials.
    2. From the GCLOUD_PROJECT environment variable.

    Returns:
        str: The Google Cloud Project ID.  Returns None if the project ID
             cannot be determined.
    """
    logger = logging.Client().logger("google_auth")
    try:
        creds, project_id = google.auth.default()  # Get credentials
        logger.log_text(f"Got project ID {project_id} from credentials.")
        return project_id
    except google.auth.exceptions.DefaultCredentialsError:
        # If no credentials are found, try to get the project ID from
        # the GCLOUD_PROJECT environment variable.
        project_id = os.environ.get("GCLOUD_PROJECT")
        if project_id:
            logger.log_text(f"Got project ID {project_id} from GCLOUD_PROJECT environment variable.")
            return project_id
        else:
            logger.log_text("Could not determine GCP project ID.")
            return None

def main():
    """Main function (for testing)."""
    try:
        creds = get_gcp_credentials()
        print(f"Credentials: {creds}")
        print(f"Project ID: {creds.project_id}")  # Access project_id from credentials
        project_id = get_gcp_project_id()
        print(f"Project ID from function: {project_id}")

        # Example of using credentials with a client library (e.g., Cloud Storage)
        # from google.cloud import storage
        # storage_client = storage.Client(credentials=creds)
        # buckets = list(storage_client.list_buckets())
        # print("Buckets:")
        # for bucket in buckets:
        #     print(f"- {bucket.name}")

    except google.auth.exceptions.DefaultCredentialsError as e:
        print(f"Error: {e}")
        print("Please ensure that you have set up your Google Cloud credentials.")
        print("You can do this by either setting the GOOGLE_APPLICATION_CREDENTIALS")
        print("environment variable or by authenticating using the gcloud CLI.")

if __name__ == "__main__":
    main()

