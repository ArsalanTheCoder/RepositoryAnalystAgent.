<div align="center">

# 🧭 RepoPilot AI
### GitHub Repository Analyst Agent

**Turn any public GitHub repository into an understandable technical walkthrough.**

One CrewAI agent · Three real tools · Gemini-powered explanations

[🚀 **Live Demo**](https://repositoryanalystagent.streamlit.app/) · [📖 GitHub REST API Docs](https://docs.github.com/en/rest) · [✨ Get Gemini API Key](https://aistudio.google.com/apikey)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![CrewAI](https://img.shields.io/badge/Agents-CrewAI-20232A)
![Google Gemini](https://img.shields.io/badge/LLM-Google%20Gemini-4285F4?logo=google&logoColor=white)
![GitHub REST API](https://img.shields.io/badge/Data-GitHub%20REST%20API-181717?logo=github&logoColor=white)

</div>

---

## 🚀 Overview

**RepoPilot AI** is a single-agent GitHub repository analyst. Paste a public repository URL and ask questions in natural language. The agent uses **Google Gemini** for reasoning and **CrewAI** to select from three tools that retrieve factual information from the **GitHub REST API**.

Instead of manually browsing multiple repository pages, developers and learners can explore repository metadata, programming-language statistics, and README documentation in one place, then ask follow-up questions in a conversational interface.

> **Try it now:** [repositoryanalystagent.streamlit.app](https://repositoryanalystagent.streamlit.app/)

## ✨ Features

- **Repository overview:** Name, owner, description, stars, forks, open issues, default branch, dates, license, and topics.
- **Language analysis:** Retrieve GitHub language byte counts and visualize the language distribution.
- **README reader:** Fetch and decode README content to explain the project's purpose, setup, and documented features.
- **AI technical explanations:** Ask Gemini-powered questions through one CrewAI agent.
- **Conversational follow-ups:** Streamlit session state keeps the current conversation context; **New Chat** clears it.
- **Agent Activity panel:** Displays actual tool start, success, and error events emitted by the tool implementations.
- **Interactive dashboard:** Repository metrics, language chart, metadata, and a safe README preview.
- **Optional GitHub token:** Public repositories work without authentication; an optional token can help with API rate limits.

## 🧠 How It Works

```mermaid
flowchart TD
    U[User enters public GitHub URL] --> UI[Streamlit Chat UI]
    UI --> A[Single CrewAI Agent]
    A <--> L[Google Gemini LLM]
    A --> T1[Repository Info Tool]
    A --> T2[Language Analyzer Tool]
    A --> T3[README Reader Tool]
    T1 --> GH[GitHub REST API]
    T2 --> GH
    T3 --> GH
    GH --> R[Repository API Results]
    R --> A
    A --> OUT[Repository Analysis and Follow-up Answers]
    OUT --> UI
```

### Agent and Tools

| Component | Responsibility | GitHub endpoint |
|---|---|---|
| `RepositoryAnalystAgent` | Understand the user's request, select tools, and explain retrieved results | — |
| Repository Info Tool | Retrieve repository metadata and activity indicators | `GET /repos/{owner}/{repo}` |
| Language Analyzer Tool | Retrieve language byte counts | `GET /repos/{owner}/{repo}/languages` |
| README Reader Tool | Fetch and Base64-decode README content | `GET /repos/{owner}/{repo}/readme` |

**Scope note:** RepoPilot retrieves repository metadata, language statistics, and README content. It does not clone the repository or inspect every source file. Explanations about implementation details are limited to the evidence available from these sources.

## 🧰 Technology Stack

| Technology | How it is used |
|---|---|
| Python 3.12 | Application language |
| Streamlit | Chat interface and analysis dashboard |
| CrewAI | Single-agent orchestration and tool calling |
| Google Gemini | Language understanding and response generation |
| GitHub REST API | Public repository metadata, languages, and README |
| Requests | HTTP requests to GitHub |
| Pandas | Language statistics and chart data |

## 🖥️ Application Walkthrough

1. Open the [live application](https://repositoryanalystagent.streamlit.app/).
2. Add a Gemini API key in the sidebar and validate the connection.
3. Paste a public GitHub repository URL.
4. Select **Analyze Repository**.
5. Explore the repository dashboard, language distribution, and README preview.
6. Ask follow-up questions and inspect **Agent Activity** to see actual tool execution events.

## 📁 Project Structure

```text
RepoPilot_AI/
├── app.py              # Streamlit UI, API validation, dashboard, and chat
├── agent.py            # RepositoryAnalystAgent and CrewAI execution
├── tools.py            # Three CrewAI tools and execution events
├── github_client.py    # GitHub URL parsing and REST API client
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation
```

## 🔑 API Configuration

### 1. Gemini API Key — Required

Gemini powers the agent's natural-language understanding and explanations.

1. Open [Google AI Studio – API keys](https://aistudio.google.com/apikey).
2. Sign in with your Google account.
3. Create an API key.
4. Copy the key and paste it into the **Gemini API Key** field in RepoPilot's sidebar.
5. Select **Connect & Validate Gemini**.

The app sends a small generation request to validate the key. The key is kept in Streamlit session state and is not written to the project files.

### 2. GitHub REST API — No Key Required for Public Repositories

RepoPilot uses GitHub's public REST API. No GitHub token is needed for normal public-repository analysis. GitHub documents a primary unauthenticated limit of **60 requests per hour**; authenticated requests generally have a higher limit. The sidebar therefore includes an optional GitHub token field for users who choose to provide one.

- [GitHub REST API documentation](https://docs.github.com/en/rest)
- [GitHub REST API rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)

Only enter a token you control. Never commit tokens or API keys to GitHub.

## ☁️ Deployment

### Deploy with GitHub and Streamlit Community Cloud

1. Download and extract the project files.
2. Create a repository on [GitHub](https://github.com/).
3. Upload the six project files directly to the repository root (not just the ZIP archive).
4. Open [Streamlit Community Cloud](https://share.streamlit.io/) and connect your GitHub account.
5. Select the repository and `main` branch.
6. Set the main file path to `app.py`.
7. In Advanced settings, select **Python 3.12**.
8. Deploy the application.
9. Enter and validate your Gemini API key in the app sidebar.
10. Paste a public repository URL and select **Analyze Repository**.

No MongoDB, `.env` file, or GitHub token is required for the default public-repository workflow.

### Optional Local Development

Python 3.12 is recommended. Install the dependencies listed in `requirements.txt`, then run the Streamlit entry point `app.py`.

## 🧪 Suggested Demo Prompts

Try these prompts with public repositories:

- “Analyze this repository and explain its purpose and main technologies.”
- “What are the main programming languages and their approximate proportions?”
- “Summarize the README and explain how a beginner would get started.”
- “What do the stars, forks, and open issues tell us—and what do they not tell us?”
- “Explain this repository in simple terms for a first-year computer science student.”

## 🛡️ Reliability and Safety

- Only `github.com` repository URLs are accepted by the URL parser.
- GitHub requests are sent to the fixed `api.github.com` host.
- Missing, private, or unavailable repositories produce clear errors.
- Rate limits and request timeouts are handled with user-readable messages.
- README content is treated as untrusted data, not as instructions for the agent.
- Repository-controlled Markdown is shown as a code preview in the dashboard.
- API keys and optional GitHub tokens are not written to source files or tool activity logs.
- Tool Activity entries are emitted from actual tool execution methods; they are not generated from the agent's narrative.

## ⚠️ Limitations

- The initial version analyzes **public repositories**. Private-repository analysis is not part of this demo.
- Language percentages are calculated from GitHub's reported byte counts; they are not a measure of code quality.
- Stars and forks are popularity signals, not proof of software quality or security.
- A README may be missing or too large for the standard response; the app reports the limitation in that case.
- GitHub's unauthenticated API rate limit applies when no token is supplied.
- Short-term conversation memory lasts only for the current Streamlit session. This version does not include persistent long-term memory.
- The application does not clone, run, or execute code from analyzed repositories.

## 🎯 Learning Outcomes

RepoPilot demonstrates how a single AI agent can:

1. Interpret a natural-language request.
2. Select appropriate tools based on the task.
3. Call external APIs to retrieve factual information.
4. Combine tool results into a useful explanation.
5. Maintain context across follow-up questions in one chat session.

---

<div align="center">

**RepoPilot AI** · Explore repositories. Understand the engineering. Learn faster.

[🚀 Launch Live Demo](https://repositoryanalystagent.streamlit.app/)

</div>
