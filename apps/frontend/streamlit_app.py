import streamlit as st
import requests

BACKEND_URL = "http://localhost:8000"

st.set_page_config(page_title="AgentCloud", page_icon="🚀")

GITHUB_INSTALL_URL = "https://github.com/apps/agentcloud-dev-a34656/installations/new"


def get_query_params():
    return st.query_params

def clear_github_params():
    st.query_params.clear()


if "repositories" not in st.session_state:
    st.session_state.repositories = []

if "github_connected" not in st.session_state:
    st.session_state.github_connected = False

if "session_id" not in st.session_state:
    st.session_state.session_id = None


params = get_query_params()
github_connected = params.get("github_connected")
session_id = params.get("session_id")

if github_connected == "true" and session_id:
    st.session_state.github_connected = True
    st.session_state.session_id = session_id
    clear_github_params()

st.title("🚀 AgentCloud")
st.subheader("GitHub Repository Access")

if not st.session_state.github_connected:
    st.write(
        """
        Connect your GitHub account to allow
        AgentCloud to access repositories that
        you authorize.
        """
    )
    st.markdown("### Connect your GitHub account")
    st.link_button("🔗 Connect GitHub", GITHUB_INSTALL_URL)


else:
    st.success("GitHub connected successfully!")
    st.markdown("### Your authorized repositories")

    if st.button("🔄 Load repositories"):
        try:
            response = requests.get(
                f"{BACKEND_URL}/github/repositories",
                params={"session_id": st.session_state.session_id},
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                st.session_state.repositories = data.get("repositories", [])
            else:
                st.error("Unable to retrieve repositories.")

        except Exception as e:
            st.error(f"Backend connection failed: {e}")

    repositories = st.session_state.repositories

    if not repositories:
        st.info("Click 'Load repositories' to retrieve your authorized repositories.")
    else:
        st.write(f"Found {len(repositories)} authorized repositories.")

        repository_options = [repo["full_name"] for repo in repositories]
        selected_repository = st.selectbox("Select repository", repository_options)

        selected_repo = next(
            repo for repo in repositories if repo["full_name"] == selected_repository
        )

        st.write(f"**Repository:** {selected_repo['full_name']}")
        st.write(f"**Visibility:** {'Private' if selected_repo['private'] else 'Public'}")
        st.write(f"**Default branch:** {selected_repo['default_branch']}")

        if st.button("🔍 Analyze Repository"):
            with st.spinner(f"Analyzing {selected_repo['full_name']}... this may take a moment."):
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/github/analyze",
                        json={
                            "session_id": st.session_state.session_id,
                            "repository_id": selected_repo["id"]
                        },
                        timeout=180
                    )
                    
                    if response.status_code == 200:
                        analysis_data = response.json()
                        st.success("Analysis complete!")
                        st.json(analysis_data)
                    else:
                        st.error(f"Analysis failed: {response.text}")
                except Exception as e:
                    st.error(f"Error communicating with backend: {e}")