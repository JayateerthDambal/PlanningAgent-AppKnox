# Planning Agent

A conversational AI agent that helps you think through goals and turn them into structured, versioned plans. You describe what you want — it asks the right questions, builds a plan, and updates it as your thinking evolves.

Built for the Appknox AI Engineer assignment.

---

## What it does

You talk to the agent like you'd talk to a PM. Tell it "I want to build a website" and it'll ask what kind, for whom, and by when. Once it has enough to work with, it generates a structured plan. You can then say "add a step for testing" or "remove the marketing bit" and it'll update the plan, show you exactly what changed, and keep a full version history.

A few things worth knowing:

- Conversations are persisted in SQLite — you can close the app and resume the chat.
- When a conversation gets long, older messages are automatically compressed into a summary so the agent doesn't lose its mind (or exceed the 8K token limit)
- The web UI shows a live plan panel on the right that updates as you chat
- Every plan edit is versioned — you can browse old versions and compare any two

---

## Getting started

### 1. Clone and set up Python

```bash
git clone https://github.com/JayateerthDambal/PlanningAgent-AppKnox.git
cd PlanningAgent-AppKnox

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

- or you can also use uv for venv creation (I prefer this method as it is insanely fast!)

### 2. Add your API key. (As I can't give mine... OpenAI credits are GOLD! :) )

```bash
cp .env.example .env
```

Open `.env` and set your OpenAI key:

```
OPENAI_API_KEY=
```

That's the only required variable. The rest have sensible defaults.

### 3. Run it

**CLI (no frontend needed):**

```bash
python main.py --mode openai
```

**API + Web UI:**

```bash
# Terminal 1 — backend
python start_api.py

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Then open `http://localhost:3000`. Log in with:

```
Email:    planner@appknox.com
Password: plan123
```

- I also provided with direct from fill button on UI.

---

## CLI commands

Once the CLI is running, you can type messages normally. A few slash commands are also available:

| Command     | What it does                      |
|-------------|-----------------------------------|
| `/show`     | Print the current plan as a table |
| `/summary`  | Show a summary panel of the plan  |
| `/versions` | List all plan versions            |
| `/exit`     | Quit                              |

To resume a previous conversation:

```bash
python main.py --conversation-id <id>
```

---

## Running tests

```bash
pytest tests/ -v
```

---

## Design decisions

**Why tool-calling instead of a prompted workflow?** (MCP's Magic)

The requirements explicitly asked for an agent, not a workflow. With tool-calling, the LLM decides what to do — ask a clarifying question, create a plan, update it, or summarize — based on context. There's no if/else dispatch in the code making that decision.
I am not using FastMCP or mcp library here, but the actual concept of the MCP (as a Protocol layer) not as jsut a library
**Why SQLite?**

It's zero-config and ships with Python. For a project like this, which is perfect for these kinds of POCs, and spinning up Postgres would be "overengineering". The schema is simple (conversations, messages, plans) and SQLite handles it fine. (and it's local DB file.)

**Why a simulated 8K limit?**

The assignment asked to simulate one. The `ContextCompressor` counts tokens at 4 chars/token (a rough but common estimate), triggers at 80% of the limit, keeps the last 6 messages intact, and compresses everything older into a summary via an LLM call (with extractive fallback if the call fails).

**Why plan versioning with immutable versions?**

Every call to `update_plan` creates a new version row in SQLite. Nothing is overwritten. This means you can always go back and compare — the version history sidebar in the web UI exposes this directly.

**Why two agent modes?**

`OpenAIPlannerLLM` uses the real OpenAI API. `RuleBasedPlannerLLM` is a keyword-based fallback that works without any API key — useful for testing or demoing offline. The CLI defaults to rule-based unless you pass `--mode openai`. I used this rule based planner, for inital testing of the DB calls but later we shifted to the OpenAI LLM call, we also have Ollama config we want to keep it local.
