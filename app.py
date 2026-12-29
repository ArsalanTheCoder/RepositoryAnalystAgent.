"""RepoPilot AI — Streamlit GitHub Repository Analyst."""

from __future__ import annotations

import hashlib
from typing import Any

import pandas as pd
import streamlit as st

from agent import DEFAULT_MODEL, run_repository_agent
from github_client import (
    GitHubAPIError,
    get_repository_dashboard,
    parse_github_repo_url,
)

st.set_page_config(
    page_title="RepoPilot AI | GitHub Repository Analyst",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .stApp { background: linear-gradient(180deg, rgba(28, 38, 58, 0.05), transparent 320px); }
    .block-container { padding-top: 1.7rem; padding-bottom: 3rem; max-width: 1420px; }
    .hero { padding: 1.35rem 1.5rem; border: 1px solid rgba(120,140,170,.25);
            border-radius: 18px; background: linear-gradient(120deg, rgba(35,49,76,.96), rgba(36,72,88,.94));
            color: #f4f7fb; margin-bottom: 1rem; }
    .hero h1 { margin: 0 0 .35rem 0; font-size: 2rem; color: #fff; }
    .hero p { margin: 0; color: #d7e1ef; font-size: 1rem; }
    .eyebrow { letter-spacing: .12em; text-transform: uppercase; font-size: .72rem; font-weight: 700; color: #9bd9d0; }
    .small-muted { color: #8b98aa; font-size: .83rem; }
    div[data-testid="stMetric"] { border: 1px solid rgba(120,140,170,.22); padding: .8rem; border-radius: 13px; background: rgba(120,140,170,.045); }
    .status-pill { display:inline-block; border:1px solid rgba(90,180,140,.45); border-radius:99px; padding:.2rem .65rem; color:#72d6a4; font-size:.75rem; }
    .section-label { font-size:.75rem; text-transform:uppercase; letter-spacing:.1em; color:#8290a4; font-weight:700; }
    div.stButton > button { border-radius: 10px; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def init_state() -> None:
    defaults: dict[str, Any] = {
        "messages": [],
        "selected_repo_url": "",
        "selected_repo": None,
        "dashboard": None,
        "agent_events": [],
        "gemini_key_fingerprint": None,
        "gemini_validated": False,
        "gemini_validation_message": "Not checked",
        "last_analysis_error": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


def fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest() if value else ""


def validate_gemini_key(api_key: str, model: str) -> tuple[bool, str]:
    """Make a real, small Gemini generation request to validate the key."""
    if not api_key.strip():
        return False, "Enter a Gemini API key first."
    try:
        from google import genai

        client = genai.Client(api_key=api_key.strip())
        model_id = model.split("/", 1)[-1]
        response = client.models.generate_content(
            model=model_id,
            contents="Reply with the single word READY.",
        )
        if not getattr(response, "text", None):
            return False, "Gemini responded, but no text was returned. Check model access."
        return True, "Gemini API connected successfully."
    except Exception as exc:
        # Avoid displaying request headers or credential-bearing strings.
        message = str(exc).replace(api_key, "[REDACTED]")
        return False, f"Gemini validation failed: {message[:360]}"


def clear_current_chat() -> None:
    st.session_state.messages = []
    st.session_state.agent_events = []
    st.session_state.last_analysis_error = None


def run_agent_turn(question: str) -> str:
    api_key = st.session_state.get("gemini_api_key_input", "")
    model = st.session_state.get("gemini_model", DEFAULT_MODEL)
    validated_fingerprint = st.session_state.get("gemini_key_fingerprint")
    if not api_key or not st.session_state.get("gemini_validated") or fingerprint(api_key) != validated_fingerprint:
        raise RuntimeError("Connect and validate your Gemini API key in the sidebar before chatting.")

    repo_url = st.session_state.get("selected_repo_url", "")
    if not repo_url:
        raise RuntimeError("Analyze a public GitHub repository before starting the conversation.")

    events: list[dict] = []
    history = list(st.session_state.messages)
    with st.spinner("RepoPilot is reasoning and using repository tools..."):
        answer = run_repository_agent(
            repo_url=repo_url,
            question=question,
            history=history,
            gemini_api_key=api_key,
            model=model,
            github_token=st.session_state.get("github_token_input", "") or None,
            event_sink=events.append,
        )
    st.session_state.agent_events = events
    return answer


# ----------------------------- Sidebar ------------------------------------
with st.sidebar:
    st.markdown("# 🧭 RepoPilot AI")
    st.caption("Your AI-powered GitHub repository analyst")
    st.divider()

    st.markdown("### 🔑 API Configuration")
    gemini_key = st.text_input(
        "Gemini API Key",
        type="password",
        key="gemini_api_key_input",
        placeholder="Paste your Gemini API key",
        help="Used only in this Streamlit session. It is not written to project files.",
    )
    st.session_state.setdefault("gemini_model", DEFAULT_MODEL)
    st.caption(f"Model: `{DEFAULT_MODEL}`")
    github_token = st.text_input(
        "GitHub token (optional)",
        type="password",
        key="github_token_input",
        placeholder="Not required for public repositories",
        help="Optional. A token can increase the REST API rate limit. Public repositories work without one.",
    )

    if st.button("🔌 Connect & Validate Gemini", use_container_width=True, type="primary"):
        with st.spinner("Validating Gemini connection..."):
            valid, message = validate_gemini_key(gemini_key, st.session_state.get("gemini_model", DEFAULT_MODEL))
        st.session_state.gemini_validated = valid
        st.session_state.gemini_key_fingerprint = fingerprint(gemini_key) if valid else None
        st.session_state.gemini_validation_message = message

    if st.session_state.gemini_validated and fingerprint(gemini_key) == st.session_state.gemini_key_fingerprint:
        st.success("Gemini connected")
    elif st.session_state.gemini_validation_message != "Not checked":
        st.error(st.session_state.gemini_validation_message)
    else:
        st.info("Gemini not connected")

    st.caption("🟢 GitHub REST API: public repositories work without a key")
    if github_token:
        st.caption("Optional GitHub token supplied for this session.")

    st.divider()
    st.markdown("### 💬 Conversation")
    if st.button("＋ New Chat", use_container_width=True):
        clear_current_chat()
        st.rerun()
    if st.button("🧹 Clear Analysis", use_container_width=True):
        clear_current_chat()
        st.session_state.selected_repo_url = ""
        st.session_state.selected_repo = None
        st.session_state.dashboard = None
        st.rerun()

    st.divider()
    st.markdown("### 🧠 Memory")
    st.success("Short-term memory: Active")
    st.caption("Current conversation context is kept in Streamlit session state. New Chat clears it.")
    st.caption("Long-term memory: Not included in this version.")
    st.divider()
    st.caption("Built with Streamlit · CrewAI · Gemini · GitHub REST API")

# ----------------------------- Main page ----------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Single-Agent Developer Tool</div>
      <h1>Understand any public GitHub repository.</h1>
      <p>Paste a repository URL. RepoPilot retrieves real GitHub data, reads the README, analyzes languages, and answers your technical questions.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown("#### 🔎 Analyze a repository")
    with st.form("repository_form", clear_on_submit=False):
        repo_url_value = st.text_input(
            "Public GitHub repository URL",
            value=st.session_state.selected_repo_url,
            placeholder="https://github.com/owner/repository",
            help="Use a public repository URL such as https://github.com/streamlit/streamlit.",
        )
        analyze_clicked = st.form_submit_button("🚀 Analyze Repository", type="primary", use_container_width=True)

    if analyze_clicked:
        if not st.session_state.get("gemini_validated") or fingerprint(gemini_key) != st.session_state.get("gemini_key_fingerprint"):
            st.error("Please enter your Gemini API key and click Connect & Validate first.")
        else:
            try:
                owner, repo = parse_github_repo_url(repo_url_value)
                st.session_state.selected_repo_url = f"https://github.com/{owner}/{repo}"
                st.session_state.selected_repo = f"{owner}/{repo}"
                st.session_state.messages = []
                st.session_state.agent_events = []
                st.session_state.last_analysis_error = None
                with st.spinner("Fetching repository dashboard data..."):
                    dashboard = get_repository_dashboard(
                        owner,
                        repo,
                        st.session_state.get("github_token_input", "") or None,
                    )
                st.session_state.dashboard = dashboard
                initial_question = (
                    f"Analyze this repository: {owner}/{repo}. Use all three tools. Explain its purpose, "
                    "repository health indicators, programming-language breakdown, documented features, "
                    "setup approach, and notable limitations. Distinguish verified data from interpretation."
                )
                st.session_state.messages.append({"role": "user", "content": "Analyze this repository and explain its technical profile."})
                try:
                    answer = run_agent_turn(initial_question)
                except Exception as exc:
                    answer = f"The GitHub dashboard loaded, but the AI analysis failed: {str(exc)[:500]}"
                    st.session_state.last_analysis_error = str(exc)[:500]
                st.session_state.messages.append({"role": "assistant", "content": answer})
                st.rerun()
            except GitHubAPIError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not analyze this repository: {str(exc)[:420]}")

# Dashboard cards
repo_data = st.session_state.get("dashboard")
if repo_data:
    info = repo_data["info"]
    st.markdown(f"### 📦 {info['full_name']}")
    st.markdown(f"{info['description']}")
    st.markdown(f"[Open repository on GitHub ↗]({info['html_url']})")

    metric_cols = st.columns(4)
    metric_cols[0].metric("⭐ Stars", f"{info['stargazers_count']:,}")
    metric_cols[1].metric("🍴 Forks", f"{info['forks_count']:,}")
    metric_cols[2].metric("🟢 Open issues", f"{info['open_issues_count']:,}")
    metric_cols[3].metric("📦 Size", f"{info['size_kb']:,} KB")

    with st.expander("Repository metadata", expanded=False):
        details_left, details_right = st.columns(2)
        with details_left:
            st.write(f"**Owner:** {info['owner']}")
            st.write(f"**Default branch:** `{info['default_branch']}`")
            st.write(f"**License:** {info['license']}")
        with details_right:
            st.write(f"**Created:** {info['created_at'] or 'Unknown'}")
            st.write(f"**Last updated:** {info['updated_at'] or 'Unknown'}")
            st.write(f"**Archived:** {'Yes' if info['archived'] else 'No'}")
        if info.get("topics"):
            st.write("**Topics:** " + " · ".join(info["topics"]))

    languages = repo_data.get("languages") or {}
    if languages:
        language_frame = pd.DataFrame(
            [{"Language": name, "Bytes": count} for name, count in sorted(languages.items(), key=lambda item: item[1], reverse=True)]
        )
        total_bytes = int(language_frame["Bytes"].sum())
        language_frame["Share"] = language_frame["Bytes"].apply(lambda value: (value / total_bytes * 100) if total_bytes else 0)
        lang_col, readme_col = st.columns([0.95, 1.05])
        with lang_col:
            st.markdown("#### 💻 Language breakdown")
            st.bar_chart(language_frame.set_index("Language")["Bytes"], use_container_width=True)
            st.dataframe(
                language_frame.assign(Share=language_frame["Share"].map(lambda value: f"{value:.1f}%"))[["Language", "Bytes", "Share"]],
                use_container_width=True,
                hide_index=True,
            )
        with readme_col:
            st.markdown("#### 📘 README preview")
            readme = repo_data.get("readme") or {}
            if readme.get("content"):
                st.caption(f"{readme.get('path', 'README')} · {len(readme['content']):,} characters shown")
                # Render as code to avoid interpreting repository-controlled Markdown/HTML in the app.
                st.code(readme["content"][:2400], language="markdown")
                if readme.get("truncated"):
                    st.caption("README preview is truncated for display.")
            elif readme.get("error"):
                st.info(f"README preview unavailable: {readme['error']}")
            else:
                st.info("No README preview is available.")
    else:
        language_error = repo_data.get("language_error")
        if language_error:
            st.info(f"Language statistics unavailable: {language_error}")
        else:
            st.info("GitHub did not return language statistics for this repository.")

    st.divider()
    st.markdown("### 🤖 Ask RepoPilot about this repository")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_prompt = st.chat_input("Ask about the repository, languages, README, or technical choices...")
    if user_prompt:
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        try:
            answer = run_agent_turn(user_prompt)
        except Exception as exc:
            answer = f"I couldn't complete that request: {str(exc)[:500]}"
            st.session_state.last_analysis_error = str(exc)[:500]
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

    with st.expander("🛠️ Agent Activity / Tool Execution", expanded=bool(st.session_state.agent_events)):
        events = st.session_state.agent_events
        if not events:
            st.caption("No agent tool calls have been recorded in this turn yet.")
        else:
            for event in events:
                icon = "✅" if event.get("status") == "success" else ("⏳" if event.get("status") == "running" else "⚠️")
                st.markdown(f"**{icon} {event.get('tool', 'Tool')}** · {event.get('status', 'unknown')} · {event.get('timestamp', '')}")
                st.caption(event.get("detail", ""))
        st.caption("These entries are recorded by the actual tool implementations. The panel shows actions, not private model reasoning.")
else:
    st.markdown("### ✨ Try a public repository")
    examples = [
        ("streamlit/streamlit", "https://github.com/streamlit/streamlit"),
        ("crewAIInc/crewAI", "https://github.com/crewAIInc/crewAI"),
        ("pallets/flask", "https://github.com/pallets/flask"),
    ]
    example_cols = st.columns(3)
    for column, (label, url) in zip(example_cols, examples):
        with column:
            st.markdown(f"**{label}**")
            st.code(url, language="text")
    st.info("Enter a public repository URL above, connect Gemini in the sidebar, and select Analyze Repository to begin.")

st.markdown(
    "<div class='small-muted'>RepoPilot AI retrieves public repository metadata, language statistics, and README content through GitHub's REST API. It does not clone repositories or inspect every source file.</div>",
    unsafe_allow_html=True,
)
