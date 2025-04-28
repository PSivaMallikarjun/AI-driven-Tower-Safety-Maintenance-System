import streamlit as st
import requests
import json
import time  # For simulating real-time updates

# Backend API URL (replace with your actual deployment URL)
API_BASE_URL = "http://your-backend-api.com/api"  # e.g., Cloud Run URL

# --- Helper Functions ---

def send_request(endpoint: str, data: dict = None, method: str = "POST") -> dict:
    """
    Sends a request to the backend API.

    Args:
        endpoint: The API endpoint (e.g., "/analyze_image", "/chat").
        data: The data to send (for POST requests).
        method: The HTTP method (POST or GET).

    Returns:
        The JSON response from the API, or None on error.
    """
    url = f"{API_BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}
    try:
        if method == "POST":
            response = requests.post(url, headers=headers, data=json.dumps(data))
        elif method == "GET":
            response = requests.get(url, headers=headers)
        else:
            raise ValueError(f"Invalid method: {method}")

        response.raise_for_status()  # Raise HTTPError for bad responses (4xx or 5xx)
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error communicating with backend: {e}")
        return None
    except json.JSONDecodeError:
        st.error("Error: Invalid JSON response from backend.")
        return None

# --- Streamlit UI ---

def main():
    """
    Main function to run the Streamlit application.
    """
    st.title("Smart Telecom Network Agent")

    # --- Sidebar ---
    st.sidebar.header("Navigation")
    selected_page = st.sidebar.radio("Choose a section", ["Drone Inspection", "SRE Chatbot"])

    # --- Main Content ---
    if selected_page == "Drone Inspection":
        drone_inspection_ui()
    elif selected_page == "SRE Chatbot":
        sre_chatbot_ui()

def drone_inspection_ui():
    """
    Streamlit UI for the Drone Inspection section.
    """
    st.header("Drone Image Analysis")
    st.write("Upload drone images to detect anomalies.")

    uploaded_file = st.file_uploader("Upload a drone image", type=["jpg", "png", "jpeg"])

    if uploaded_file is not None:
        st.image(uploaded_file, caption="Uploaded Image", use_column_width=True)

        if st.button("Analyze Image"):
            # Send the image to the backend for analysis
            files = {"image": uploaded_file.getvalue()}  # Prepare file upload
            try:
                response = requests.post(f"{API_BASE_URL}/analyze_image", files=files)
                response.raise_for_status()
                results = response.json()
                st.success("Image analysis complete!")
                st.write("Results:")
                st.json(results)  # Display results
                #  Display any relevant visualizations (e.g., bounding boxes)
                #  Here, we'd need the backend to return the visualization data.
            except requests.exceptions.RequestException as e:
                st.error(f"Failed to analyze image: {e}")
            except json.JSONDecodeError:
                st.error("Error: Invalid JSON response from backend.")
        else:
            st.error("Failed to analyze image. Please check the backend.")

def sre_chatbot_ui():
    """
    Streamlit UI for the SRE Chatbot section.
    """
    st.header("SRE Chatbot")
    st.write("Ask questions about the telecom network.")

    # Initialize session state for chat history
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    user_input = st.text_input("Your question:", key="user_input")

    if st.button("Send"):
        # Validate user input
        if not user_input.strip():
            st.error("Please enter a question before sending.")
        else:
            # Send the user input to the backend
            response = send_request("/chat", {"message": user_input})
            if response:
                chatbot_response = response.get("response", "No response from chatbot.")  #handle none
                st.session_state.chat_history.append(("You", user_input))
                st.session_state.chat_history.append(("Chatbot", chatbot_response))
                st.text_input("Your question:", key="user_input", value="") # Clear input box
            else:
                st.error("Failed to get response from chatbot. Please try again.")

    # Display chat history
    for sender, message in st.session_state.chat_history:
        if sender == "You":
            st.write(f"<div style='background-color: #E2E8ECFF; padding: 8px; border-radius: 8px; margin-bottom: 5px; text-align: right;'>{message}</div>", unsafe_allow_html=True)
        else:
            st.write(f"<div style='background-color: #f0f4c3; padding: 8px; border-radius: 8px; margin-bottom: 5px;'>{message}</div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()
