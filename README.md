# APEX — AI Software Engineer Agent

> Your senior Java/Spring Boot/Python/AWS engineer, powered by Claude.  
> Reads Confluence pages, browses Bitbucket repos, and writes production-quality code.

---

## What APEX Can Do

| Capability | Details |
|---|---|
| 🔍 **Search Confluence** | Searches your internal Confluence by keyword, fetches full page content |
| 📄 **Read Confluence Pages** | Paste any Confluence URL or page ID — APEX reads the spec before coding |
| 📂 **Browse Bitbucket** | Lists repos, browses folders, reads files to match your team's conventions |
| 🔎 **Search Bitbucket Code** | Finds existing implementations across repos |
| ☕ **Java / Spring Boot** | REST APIs, JPA entities, Kafka, Security, Actuator, full Maven projects |
| 🐍 **Python / AWS** | FastAPI, Lambda, boto3, SQS/SNS/S3/DynamoDB, pytest |
| 🧪 **Unit Tests** | JUnit 5 + Mockito + AssertJ for Java; pytest + moto for Python |
| 🏗 **Project Scaffolding** | Full Maven project with pom.xml, Dockerfile, application.yml, .gitignore |
| 💾 **Writes Files to Disk** | All generated code saved to `./generated_code/` |

---

## Prerequisites

- Python 3.9+
- VPN connected to your corporate network
- Anthropic API key from [console.anthropic.com](https://console.anthropic.com)
- Confluence + Bitbucket credentials (username/password)

---

## Quick Start

### 1. Clone & Setup

```bash
git clone <your-repo-url> apex-agent
cd apex-agent
bash scripts/setup.sh
```

The setup script will:
- Create a Python virtual environment
- Install all dependencies
- Create a `.env` file from the template for you to fill in

### 2. Configure Credentials

Edit the `.env` file:

```bash
nano .env   # or use any text editor
```

Fill in:
```env
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxx

CONFLUENCE_URL=https://confluence.yourcompany.com
CONFLUENCE_USERNAME=your.email@jpmc.com
CONFLUENCE_PASSWORD=your_password
CONFLUENCE_SPACE_KEY=ENG

BITBUCKET_URL=https://bitbucket.yourcompany.com
BITBUCKET_USERNAME=your.username
BITBUCKET_PASSWORD=your_password
BITBUCKET_PROJECT_KEY=PROJ
```

### 3. Start the Agent

**Web UI (recommended):**
```bash
bash scripts/start.sh
# Opens http://localhost:8000 in your browser automatically
```

**CLI (terminal):**
```bash
source .venv/bin/activate
python cli/cli.py
```

**Single command via CLI:**
```bash
python cli/cli.py "Read the Confluence page at pageId=123456 and implement the service"
```

---

## Usage Examples

### Give it a Confluence URL
```
Read https://confluence.company.com/display/ENG/Order+Service+API and implement
a complete Spring Boot service with REST endpoints, JPA entities, and unit tests.
```

### Search Confluence by topic
```
Search Confluence for "Payment Gateway integration" and build the service following
whatever spec you find there.
```

### Reference an existing Bitbucket repo
```
Browse the account-service repo in the BACKEND project. Understand its structure,
then add a new endpoint POST /accounts/{id}/freeze following the same patterns.
```

### Build from scratch
```
Create a new Spring Boot microservice called fraud-detection-service in the
com.jpmc.risk package. It should have a REST endpoint that accepts a transaction
and returns a risk score. Include JPA entity, service layer, controller, and
JUnit tests with Mockito.
```

### Python + AWS Lambda
```
Search Confluence for the "S3 Event Processing" runbook and implement a Python
AWS Lambda that processes S3 events, with proper error handling and pytest tests.
```

---

## Project Structure

```
apex-agent/
├── .env                    ← Your credentials (never commit this)
├── .env.example            ← Template
├── requirements.txt        ← Python dependencies
│
├── backend/
│   ├── server.py           ← FastAPI server (REST + SSE streaming)
│   ├── core_agent.py       ← LangChain agent + system prompt
│   └── tools/
│       ├── confluence_tools.py   ← Search, fetch, browse Confluence
│       ├── bitbucket_tools.py    ← List repos, read files, search code
│       └── code_tools.py         ← Write files, scaffold projects
│
├── frontend/
│   └── index.html          ← Web UI (served by FastAPI)
│
├── cli/
│   └── cli.py              ← Rich terminal CLI
│
├── scripts/
│   ├── setup.sh            ← One-time setup
│   └── start.sh            ← Start backend + open browser
│
├── generated_code/         ← All generated code written here
└── vector_store/           ← Local embeddings cache (optional RAG)
```

---

## Architecture

```
Web UI / CLI
     │
     ▼
FastAPI Backend (server.py)          ← SSE streaming + REST
     │
     ▼
LangChain Agent (core_agent.py)      ← Claude claude-sonnet-4 + tool calling
     │
     ├── confluence_search()          → Confluence REST API
     ├── confluence_get_page()        → Fetch full page content
     ├── confluence_get_child_pages() → Discover sub-pages
     ├── bitbucket_list_repos()       → List project repos
     ├── bitbucket_browse_repo()      → Browse folder structure
     ├── bitbucket_read_file()        → Read any file in any repo
     ├── bitbucket_search_code()      → Full-text code search
     ├── write_code_file()            → Save generated files to disk
     ├── create_spring_boot_scaffold()→ Full Maven project structure
     ├── list_generated_files()       → Show what's been written
     └── read_generated_file()        → Review existing output
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Cannot reach APEX server` | Run `bash scripts/start.sh` first |
| `Confluence search error: 401` | Check CONFLUENCE_USERNAME/PASSWORD in .env |
| `Confluence search error: SSL` | Normal for corp networks — SSL verification is disabled by default |
| `Bitbucket browse error: 404` | Check BITBUCKET_PROJECT_KEY in .env |
| VPN not working | Make sure you're connected before starting |
| Agent stuck | Ctrl+C and restart; check `.env` has correct API key |

---

## Security Notes

- `.env` is in `.gitignore` — **never commit credentials**
- All traffic stays on your local machine and corporate VPN
- No data is sent to third parties except the Anthropic API (your prompts + Confluence/Bitbucket content)
- Consider using a read-only Confluence/Bitbucket account for the agent

---

## Adding Custom Tools

To add a new tool (e.g. a JPMC internal API), create a function in `backend/tools/` and add it to `ALL_TOOLS` in `backend/core_agent.py`:

```python
@tool
def my_custom_tool(query: str) -> str:
    """Description of what this tool does — this is what the agent reads."""
    # your implementation
    return result
```
