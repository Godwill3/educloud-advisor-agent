# Educloud Academy Study Advisor Agent

An AI-powered Student Study Advisor built with **Amazon Bedrock AgentCore**, the **Strands Agents SDK**, and **Google Gemini (`gemini-3.5-flash-lite`)**.

When a student shares their background and learning goals, the agent assesses their skill level (`beginner`, `intermediate`, or `advanced`), calls its `recommend_educloud_courses` tool, recommends tailored hands-on courses from [Educloud Academy](https://www.educloud.academy/), and remembers context across turns using **AgentCore Memory**.

---

## Project Structure

```text
EducloudAdvisor/
├── agentcore/
│   ├── agentcore.json                # AgentCore runtime & memory configuration
│   ├── aws-targets.json              # Target AWS account & region (us-east-1)
│   └── cdk/
│       └── lib/cdk-stack.ts          # AWS CDK stack (injects GEMINI_API_KEY at deploy time)
├── app/
│   └── agent/
│       ├── main.py                   # Agent entrypoint, system prompt, tools & streaming handler
│       ├── model/load.py             # GeminiModel loader (Google AI Studio / vertexai=False)
│       ├── memory/session.py         # AgentCore Memory session manager (SEMANTIC + EPISODIC)
│       ├── parse.py                  # Payload parser for incoming requests
│       ├── pyproject.toml            # Python project metadata & dependencies
│       └── requirements.txt          # Pip requirements file
├── .gitignore                        # Excludes .env, .venv/, caches & local traces
└── README.md
```

---

## Prerequisites

- **Python 3.10+**
- **Node.js & npm** (for AWS CDK and the AgentCore CLI)
- **AWS CLI** installed and configured with an IAM user/role that has Bedrock AgentCore & CloudFormation permissions
- **Google AI Studio API Key** (`GEMINI_API_KEY`) for Gemini Developer API access

---

## Step-by-Step Guide (In Order)

### Step 1: Configure AWS CLI and Verify Your Account

```powershell
aws configure
aws sts get-caller-identity
```

Confirm that your active AWS account and region match `agentcore/aws-targets.json` (`us-east-1`).

---

### Step 2: Create or Clone the Project

To start from this repository:

```powershell
git clone https://github.com/Godwill3/educloud-advisor-agent.git
cd educloud-advisor-agent
```

*(If scaffolding from scratch with the AgentCore CLI, run:)*

```powershell
agentcore create --name EducloudAdvisor --template agent-python-strands
cd EducloudAdvisor
```

---

### Step 3: Set Up the Python Environment and Install Dependencies

Create and activate a virtual environment inside `app/agent`, then install the required packages:

```powershell
cd app/agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Core packages installed (synced with `app/agent/pyproject.toml`):
- `bedrock-agentcore[strands-agents]>=1.18.1,<2.0.0`
- `strands-agents[gemini]>=1.62.0,<2.0.0`
- `google-genai>=2.33.0`
- `botocore[crt]~=1.43.0`
- `aws-opentelemetry-distro~=0.21.0`

---

### Step 4: Configure the Model Loader (`app/agent/model/load.py`) and API Key

`app/agent/model/load.py` uses Strands' `GeminiModel` configured for the **Google AI Studio (Gemini Developer API)** path (`vertexai: False`) with `model_id="gemini-3.5-flash-lite"`, reading `GEMINI_API_KEY` from your environment or a local `.env` file.

Set your key locally (never commit your key to Git):

**Option A — Environment variable (PowerShell):**
```powershell
$env:GEMINI_API_KEY = "your-google-ai-studio-api-key"
```

**Option B — Local `.env` file (ignored by `.gitignore`):**
```env
GEMINI_API_KEY=your-google-ai-studio-api-key
```

---

### Step 5: Build the Study Advisor Logic and Course Recommendation Tool (`app/agent/main.py`)

`app/agent/main.py` wires together:
1. **`DEFAULT_SYSTEM_PROMPT`** — instructs the agent to greet the student, assess their current background and career goals, call `recommend_educloud_courses`, and guide them to enroll at `https://www.educloud.academy/`.
2. **`EDUCLOUD_COURSES`** — structured course catalog tagged by `beginner`, `intermediate`, and `advanced` levels with focus areas, hands-on projects, and enrollment links.
3. **`@tool recommend_educloud_courses(skill_level, goal)`** — filters and returns matching Educloud Academy courses for the student's level and goals.
4. **`@tool add_numbers(a, b)`** — utility tool demonstrating multi-tool registration.
5. **`_get_agent(session_id, actor_id)`** — cached Strands `Agent` builder attaching AgentCore Memory when configured.
6. **`@app.entrypoint async def invoke(payload, context)`** — `BedrockAgentCoreApp` streaming handler that parses the prompt, runs `agent.stream_async(...)`, and yields response chunks in real time.

---

### Step 6: Run and Test Locally

From the project root (`EducloudAdvisor`):

```powershell
agentcore dev --mode browser
```

Test the end-to-end conversation flow:
1. **Student enters background:** *"Hi, I'm a complete beginner in cloud computing and I want to start building on AWS. What should I study?"*
2. **Agent assesses & recommends:** The agent identifies the student as a beginner, calls `recommend_educloud_courses`, and recommends beginner Educloud Academy courses with hands-on projects and the enrollment link (`https://www.educloud.academy/`).
3. **Follow-up memory check:** Ask a follow-up like *"Which of those should I take first if I only have 5 hours a week?"* to verify multi-turn context.

---

### Step 7: Wire `GEMINI_API_KEY` for AWS Deployment (`agentcore/cdk/lib/cdk-stack.ts`)

`agentcore/cdk/lib/cdk-stack.ts` reads `GEMINI_API_KEY` from your local deploy environment (or gitignored `.env` / `.env.local`) at deploy time and injects it into the deployed `agent` runtime using:

```ts
this.application.runtime('agent').addEnvironmentVariable('GEMINI_API_KEY', geminiApiKey);
```

This keeps your API key out of Git while making it available inside the AWS-hosted AgentCore Runtime.

---

### Step 8: Deploy to AWS Bedrock AgentCore and Test in the Cloud

From the project root (`EducloudAdvisor`), with `GEMINI_API_KEY` set in your environment or `.env`:

```powershell
agentcore deploy
agentcore status
agentcore invoke '{"prompt": "I am a complete beginner in cloud computing. Which Educloud courses should I take?"}'
```

---

### Step 9: Commit and Push Safely to GitHub

Before pushing any changes, confirm `.env` and `.venv/` are excluded from Git:

```powershell
git status -u
git add .
git commit -m "Update Educloud Academy Study Advisor agent"
git push -u origin main
```

---

## Security Notes

- **Never commit `.env`, `.env.local`, or `.venv/`** to version control.
- Always run `git status -u` before staging files to verify no secret files are tracked.
- Rotate your `GEMINI_API_KEY` immediately in Google AI Studio if it is ever exposed.
