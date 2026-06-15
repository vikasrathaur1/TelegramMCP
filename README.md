# FinSaathi Telegram Bot
> Telegram + Claude API + MCP Server integration for Bajaj Finance

## Architecture
```
Telegram User → Python Bot → Claude API (with MCP) → Your MCP Server on Render
                                    ↓
                          Claude formats response
                                    ↓
                            Telegram User ✅
```

## Setup

### Step 1 — Create Telegram Bot
1. Open Telegram → search **@BotFather**
2. Send `/newbot`
3. Give it a name: `FinSaathi`
4. Give it a username: `finsaathi_bot` (must be unique)
5. Copy the **Bot Token**

### Step 2 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 3 — Configure environment
```bash
cp .env.example .env
# Edit .env and fill in your tokens
```

### Step 4 — Run locally
```bash
python bot.py
```

### Step 5 — Test on Telegram
- Open your bot on Telegram
- Send `/start`
- Ask anything: *"What is my loan status?"*

---

## Commands
| Command | Description |
|---------|-------------|
| `/start` | Welcome message + reset history |
| `/reset` | Clear conversation history |
| Any text | Routed to Claude + MCP |

---

## Deploy to Render (Production)
1. Push this folder to GitHub
2. Create new **Web Service** on Render
3. Set environment variables in Render dashboard
4. Start command: `python bot.py`

---

## Files
```
telegram-mcp-bot/
├── bot.py              # Main bot logic
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variables template
└── README.md
```
