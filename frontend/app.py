
import json
import requests
import streamlit as st


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="PolicyPilot | HR Assistant",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# BACKEND CONFIGURATION
# ==========================================

BASE_API_URL = "http://127.0.0.1:8000"

LOGIN_URL = f"{BASE_API_URL}/auth/login"
CHAT_URL = f"{BASE_API_URL}/chat/query"

UPLOAD_URL = f"{BASE_API_URL}/policies/upload"

REQUEST_TIMEOUT = 180


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "messages": [],
    "logged_in": False,
    "employee": None,
    "current_page": "Chat",
    "pending_upload": None,
    "upload_history": []
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown(
    """
    <style>

    :root {
        color-scheme: light;
    }

    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background: #F8FAFC !important;
        color: #334155 !important;
    }

    [data-testid="stHeader"] {
        background: #F8FAFC !important;
    }

    .block-container {
        max-width: 1200px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }

    /* SIDEBAR */

    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div:first-child {
        background: #172554 !important;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #F8FAFC !important;
    }

    .brand-title {
        font-size: 26px;
        font-weight: 800;
        color: white !important;
    }

    .brand-subtitle {
        color: #C7D2FE !important;
        font-size: 12px;
        margin-top: 5px;
    }

    [data-testid="stSidebar"] .stButton button {
        background: #6D5AE6 !important;
        color: white !important;
        border: none !important;
        border-radius: 9px;
        font-weight: 600;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        color: white !important;
    }

    /* HERO */

    .hero {
        background: linear-gradient(
            120deg,
            #172554 0%,
            #312E81 60%,
            #5945D6 100%
        );
        padding: 34px;
        border-radius: 18px;
        margin-bottom: 28px;
        box-shadow: 0 8px 25px rgba(23, 37, 84, 0.12);
    }

    .hero h1 {
        color: white !important;
        font-size: 32px;
        font-weight: 750;
        margin: 0;
    }

    .hero p {
        color: #E0E7FF !important;
        font-size: 15px;
        margin-top: 10px;
    }

    .status-badge {
        display: inline-block;
        background: rgba(255,255,255,0.14);
        color: white !important;
        border: 1px solid rgba(255,255,255,0.25);
        border-radius: 20px;
        padding: 7px 13px;
        font-size: 12px;
        margin-top: 12px;
    }

    /* CARDS */

    .content-card {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 18px;
    }

    .content-card h3 {
        color: #172554 !important;
    }

    .content-card p {
        color: #64748B !important;
    }

    /* INPUTS */

    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stFileUploader label {
        color: #172554 !important;
        font-weight: 600 !important;
    }

    .stTextInput input,
    .stTextArea textarea {
        background: white !important;
        color: #172554 !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 9px !important;
    }

    /* BUTTONS */

    .stButton button,
    .stFormSubmitButton button {
        background: #6D5AE6 !important;
        color: white !important;
        border: none !important;
        border-radius: 9px !important;
        font-weight: 600 !important;
    }

    .stButton button:hover,
    .stFormSubmitButton button:hover {
        background: #5145CD !important;
        color: white !important;
    }

    /* CHAT */

    [data-testid="stChatMessage"] {
        background: white !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 14px;
        padding: 17px;
        margin-bottom: 14px;
        box-shadow: 0 3px 12px rgba(15,23,42,0.035);
    }

    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li,
    [data-testid="stChatMessage"] strong {
        color: #334155 !important;
    }

    [data-testid="stChatMessage"] h1,
    [data-testid="stChatMessage"] h2,
    [data-testid="stChatMessage"] h3 {
        color: #172554 !important;
    }

    /* TABLES */

    [data-testid="stMarkdownContainer"] table {
        width: 100% !important;
        border-collapse: collapse !important;
        background: white !important;
    }

    [data-testid="stMarkdownContainer"] thead tr {
        background: #172554 !important;
    }

    [data-testid="stMarkdownContainer"] thead th {
        background: #172554 !important;
        color: white !important;
        padding: 12px !important;
        border: 1px solid #334155 !important;
    }

    [data-testid="stMarkdownContainer"] tbody td {
        background: white !important;
        color: #334155 !important;
        padding: 11px !important;
        border: 1px solid #CBD5E1 !important;
    }

    /* CHAT INPUT */

    [data-testid="stBottom"] {
        background: #F8FAFC !important;
        border-top: 1px solid #E2E8F0 !important;
    }

    [data-testid="stChatInput"] {
        background: white !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 14px !important;
    }

    [data-testid="stChatInput"] textarea {
        color: #172554 !important;
        background: white !important;
        -webkit-text-fill-color: #172554 !important;
    }

    .welcome-card {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 30px;
        text-align: center;
        margin-bottom: 22px;
    }

    .welcome-title {
        color: #172554 !important;
        font-size: 21px;
        font-weight: 700;
    }

    .welcome-description {
        color: #64748B !important;
        font-size: 14px;
        margin-top: 8px;
    }

    .response-unavailable {
        background: #FFF7ED;
        border: 1px solid #FDBA74;
        border-radius: 15px;
        padding: 22px;
        margin: 10px 0;
    }

    .response-unavailable h3 {
        color: #9A3412 !important;
    }

    .response-unavailable p,
    .response-unavailable li {
        color: #7C2D12 !important;
        font-size: 14px;
        line-height: 1.7;
    }

    hr {
        border-color: #E2E8F0 !important;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def show_hero(title, description):
    st.html(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{description}</p>
            <div class="status-badge">
                ● PolicyPilot Ready
            </div>
        </div>
        """
    )


def get_error_message(response):
    try:
        data = response.json()
        return data.get("detail", response.text)
    except Exception:
        return response.text


def is_manager_user(employee=None):
    """Return True only when the logged-in user has the manager role."""

    user = employee if employee is not None else st.session_state.get("employee")
    if not isinstance(user, dict):
        return False

    return str(user.get("role", "")).strip().lower() == "manager"


def metadata_to_dict(metadata):
    """Convert metadata response into a dictionary."""

    if hasattr(metadata, "model_dump"):
        return metadata.model_dump()

    if isinstance(metadata, dict):
        return metadata

    if isinstance(metadata, str):
        try:
            parsed = json.loads(metadata)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

    return {}


# ==========================================
# LOGIN SCREEN
# ==========================================

def login_screen():

    show_hero(
        "HR Policy Assistant",
        "Your intelligent assistant for country-specific HR policies. "
        "Get reliable, evidence-based HR answers."
    )

    st.markdown(
        """
        <div class="content-card" style="text-align:center;">
            <h3>📘 Welcome to PolicyPilot</h3>
            <p>
                Login using your employee ID to access
                your organization's HR policies.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    with st.form("employee_login_form"):

        employee_id = st.text_input(
            "Employee ID",
            placeholder="Enter your Employee ID"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if submitted:

            if not employee_id.strip():
                st.error("Please enter your Employee ID.")

            else:
                try:
                    with st.spinner("Verifying employee details..."):

                        response = requests.post(
                            LOGIN_URL,
                            json={
                                "employee_id": employee_id.strip()
                            },
                            timeout=15
                        )

                    if response.status_code == 200:

                        result = response.json()

                        st.session_state.employee = result["employee"]
                        st.session_state.logged_in = True
                        st.session_state.messages = []
                        st.session_state.pending_upload = None
                        st.session_state.current_page = "Chat"
                        st.session_state.pop("navigation_radio", None)

                        st.success("Login successful!")
                        st.rerun()

                    elif response.status_code == 401:
                        st.error("Invalid Employee ID.")

                    else:
                        st.error(
                            f"Login failed: {get_error_message(response)}"
                        )

                except requests.exceptions.RequestException as error:
                    st.error(f"Unable to connect to backend: {error}")


# ==========================================
# SIDEBAR
# ==========================================

def render_sidebar():

    employee = st.session_state.employee

    with st.sidebar:

        st.markdown(
            """
            <div class="brand-title">📘 PolicyPilot</div>
            <div class="brand-subtitle">
                Multi-Country HR Policy Assistant
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        st.markdown("### Employee Profile")

        st.markdown(
            f"""
            **Name:** {employee["name"]}

            **Employee ID:** {employee["employee_id"]}

            **Country:** {employee["country"]}

            **Role:** {employee["role"].title()}
            """
        )

        st.divider()

        st.markdown("### Navigation")

        is_manager = is_manager_user(employee)
        nav_options = (
            ["Chat", "Upload", "Policy Management"]
            if is_manager
            else ["Chat"]
        )

        if st.session_state.current_page not in nav_options:
            st.session_state.current_page = "Chat"

        if (
            "navigation_radio" in st.session_state
            and st.session_state["navigation_radio"] not in nav_options
        ):
            st.session_state["navigation_radio"] = "Chat"

        selected_page = st.radio(
            "Go to",
            nav_options,
            key="navigation_radio",
            label_visibility="collapsed"
        )

        st.session_state.current_page = selected_page

        st.divider()

        if st.button("Logout", use_container_width=True):

            st.session_state.logged_in = False
            st.session_state.employee = None
            st.session_state.messages = []
            st.session_state.pending_upload = None
            st.session_state.current_page = "Chat"
            st.session_state.pop("navigation_radio", None)

            st.rerun()

        st.divider()

        st.markdown(
            """
            <div style="color:#C7D2FE; font-size:12px;">
                Powered by<br>
                CrewAI • Milvus • FastAPI
            </div>
            """,
            unsafe_allow_html=True
        )


# ==========================================
# CHAT PAGE
# ==========================================

def chat_page():

    employee = st.session_state.employee

    show_hero(
        "HR Policy Assistant",
        "Ask questions about your HR policies and get "
        "evidence-based answers specific to your country."
    )

    st.markdown(
        '<h3 style="color:#172554;">Your Conversation</h3>',
        unsafe_allow_html=True
    )

    if not st.session_state.messages:

        st.html(
            """
            <div class="welcome-card">
                <div style="font-size:38px;">💬</div>
                <div class="welcome-title">
                    How can I help you today?
                </div>
                <div class="welcome-description">
                    Ask about annual leave, attendance,
                    employee benefits or company policies.
                </div>
            </div>
            """
        )

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            if message.get("type") == "unavailable":
                st.html(message["content"])
            else:
                st.markdown(message["content"])

    employee_question = st.chat_input(
        "Ask your HR policy question..."
    )

    if employee_question:

        st.session_state.messages.append(
            {
                "role": "user",
                "content": employee_question
            }
        )

        with st.chat_message("user"):
            st.markdown(employee_question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Analyzing HR policies and reviewing evidence..."
            ):

                try:

                    response = requests.post(
                        CHAT_URL,
                        json={
                            "employee_id": employee["employee_id"],
                            "employee_question": employee_question
                        },
                        timeout=REQUEST_TIMEOUT
                    )

                    response.raise_for_status()

                    result = response.json()
                    answer_data = result["answer"]

                    if answer_data["review_status"] == "APPROVED":

                        answer = answer_data["answer"]

                        st.markdown(answer)

                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": answer,
                                "type": "approved"
                            }
                        )

                    elif answer_data["review_status"] == "NEEDS_REVISION":

                        unavailable_html = """
                        <div class="response-unavailable">

                            <div style="font-size:28px;">🛡️</div>

                            <h3>
                                We couldn't verify a reliable answer.
                            </h3>

                            <p>
                                The available policy information does not
                                currently support a sufficiently reliable
                                response to your question.
                            </p>

                            <p>
                                To avoid providing misleading or incorrect
                                HR information, this response has not been shared.
                            </p>

                            <strong style="color:#9A3412;">
                                What you can do:
                            </strong>

                            <ul>
                                <li>Rephrase your question.</li>
                                <li>Contact your HR representative for clarification.</li>
                                <li>Try again when relevant policy information is available.</li>
                            </ul>

                        </div>
                        """

                        st.html(unavailable_html)

                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": unavailable_html,
                                "type": "unavailable"
                            }
                        )

                    else:

                        st.error(
                            "We could not verify the response status. "
                            "Please try again later."
                        )

                except requests.exceptions.Timeout:

                    st.error(
                        "The request took too long. Please try again."
                    )

                except requests.exceptions.HTTPError as error:

                    st.error(
                        f"Backend returned an error: {get_error_message(response)}"
                    )

                except requests.exceptions.RequestException as error:

                    st.error(
                        f"Unable to connect to PolicyPilot backend: {error}"
                    )

                except (KeyError, ValueError) as error:

                    st.error(
                        f"Unexpected API response: {error}"
                    )


# ==========================================
# UPLOAD PAGE
# ==========================================

def upload_page():

    if not is_manager_user():
        st.error("Access denied: Only managers can upload HR policy documents.")
        return

    show_hero(
        "Policy Document Upload",
        "Upload HR policy documents and extract their metadata "
        "before registering them in the knowledge base."
    )

    st.markdown("### Upload a New Policy")

    st.info(
        "Supported formats: PDF and DOCX. "
        "The Document Analyzer will extract policy metadata."
    )

    uploaded_file = st.file_uploader(
        "Choose an HR policy document",
        type=["pdf", "docx"],
        help="Select a PDF or DOCX HR policy document."
    )

    if uploaded_file:

        st.success(f"Selected file: {uploaded_file.name}")

        if st.button(
            "Upload and Analyze Document",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Uploading document and analyzing policy metadata..."
                ):

                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type
                        )
                    }

                    response = requests.post(
                        UPLOAD_URL,
                        files=files,
                        timeout=REQUEST_TIMEOUT
                    )

                response.raise_for_status()

                result = response.json()

                metadata = metadata_to_dict(
                    result.get("metadata", {})
                )

                st.session_state.pending_upload = {
                    "upload_id": result.get("upload_id"),
                    "filename": result.get("filename", uploaded_file.name),
                    "metadata": metadata,
                    "upload_result": result
                }

                st.success("Document uploaded and analyzed successfully!")

                st.rerun()

            except requests.exceptions.RequestException as error:

                st.error(
                    f"Upload failed: {get_error_message(response) if 'response' in locals() else str(error)}"
                )

            except Exception as error:
                st.error(f"Unexpected upload error: {error}")

    # --------------------------------------
    # METADATA REVIEW
    # --------------------------------------

    pending = st.session_state.pending_upload

    if pending:

        st.divider()

        st.markdown("### Extracted Policy Metadata")

        st.write(
            "Review the extracted information. "
            "You can correct or complete the metadata before confirmation."
        )

        metadata = pending.get("metadata", {})

        if metadata:

            with st.form("metadata_review_form"):

                edited_metadata = {}

                for key, value in metadata.items():

                    if isinstance(value, (dict, list)):
                        display_value = json.dumps(value)
                    elif value is None:
                        display_value = ""
                    else:
                        display_value = str(value)

                    edited_metadata[key] = st.text_input(
                        key.replace("_", " ").title(),
                        value=display_value,
                        key=f"metadata_{key}"
                    )

                metadata_submitted = st.form_submit_button(
                    "Save Metadata",
                    use_container_width=True
                )

                if metadata_submitted:

                    try:

                        with st.spinner("Saving metadata..."):

                            response = requests.post(
                                f"{BASE_API_URL}/policies/"
                                f"{pending['upload_id']}/metadata",
                                json={
                                    "admin_data": edited_metadata
                                },
                                timeout=REQUEST_TIMEOUT
                            )

                        response.raise_for_status()

                        updated_result = response.json()

                        updated_metadata = metadata_to_dict(
                            updated_result.get(
                                "metadata",
                                edited_metadata
                            )
                        )

                        pending["metadata"] = updated_metadata

                        pending["upload_result"] = updated_result

                        st.session_state.pending_upload = pending

                        st.success("Metadata saved successfully.")

                        st.rerun()

                    except requests.exceptions.RequestException as error:

                        st.error(
                            f"Metadata update failed: "
                            f"{get_error_message(response) if 'response' in locals() else str(error)}"
                        )

            st.caption(
                "Save Metadata sends the edited fields to the backend. "
                "You must confirm registration separately."
            )

        else:

            st.warning(
                "No metadata dictionary was returned by the backend. "
                "Check the upload response below."
            )

        with st.expander("View complete analyzer response"):
            st.json(pending.get("upload_result", {}))

        st.divider()

        st.markdown("### Confirm Policy Registration")

        st.warning(
            "Confirm only after reviewing the document metadata. "
            "This action starts the policy registration and ingestion workflow."
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "Confirm and Register Policy",
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Registering policy and processing document..."
                    ):

                        response = requests.post(
                            f"{BASE_API_URL}/policies/"
                            f"{pending['upload_id']}/confirm",
                            timeout=REQUEST_TIMEOUT
                        )

                    response.raise_for_status()

                    confirmation_result = response.json()

                    st.session_state.upload_history.append(
                        {
                            "filename": pending["filename"],
                            "upload_id": pending["upload_id"],
                            "metadata": pending["metadata"],
                            "confirmation": confirmation_result
                        }
                    )

                    st.session_state.pending_upload = None

                    st.success(
                        "Policy registration request completed."
                    )

                    st.json(confirmation_result)

                    st.rerun()

                except requests.exceptions.RequestException as error:

                    st.error(
                        f"Policy confirmation failed: "
                        f"{get_error_message(response) if 'response' in locals() else str(error)}"
                    )

        with col2:

            if st.button(
                "Clear Pending Upload",
                use_container_width=True
            ):

                st.session_state.pending_upload = None
                st.rerun()


# ==========================================
# POLICY MANAGEMENT PAGE
# ==========================================

def policy_management_page():

    if not is_manager_user():
        st.error("Access denied: Only managers can access policy management.")
        return

    show_hero(
        "Policy Management",
        "Review policy uploads and their registration results."
    )

    st.markdown("### Recent Uploads")

    st.info(
        "This page currently displays uploads completed during "
        "the current Streamlit session. Persistent policy listing "
        "requires a policy-listing API from the backend."
    )

    history = st.session_state.upload_history

    if not history:

        st.markdown(
            """
            <div class="content-card">
                <h3>📄 No completed uploads yet</h3>
                <p>
                    Upload an HR policy document and confirm its
                    registration to see it here.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        return

    st.metric(
        "Completed Uploads in This Session",
        len(history)
    )

    for index, item in enumerate(reversed(history), start=1):

        with st.expander(
            f"{index}. {item['filename']}"
        ):

            st.markdown("**Upload ID**")
            st.code(item["upload_id"])

            st.markdown("**Metadata**")
            st.json(item.get("metadata", {}))

            st.markdown("**Registration Result**")
            st.json(item.get("confirmation", {}))


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if st.session_state.logged_in and st.session_state.employee:

    render_sidebar()

    current_page = st.session_state.current_page
    is_manager = is_manager_user(st.session_state.employee)

    if current_page == "Chat":
        chat_page()

    elif current_page == "Upload" and is_manager:
        upload_page()

    elif current_page == "Policy Management" and is_manager:
        policy_management_page()

    else:
        chat_page()

else:
    login_screen()
