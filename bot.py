import os
import logging
import anthropic
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
from dotenv import load_dotenv

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN   = os.getenv("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
MCP_SERVER_URL   = os.getenv("MCP_SERVER_URL", "https://financial-mcp-poc.onrender.com/sse")

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── Anthropic client ──────────────────────────────────────────────────────────
client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ── System prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are FinSaathi, a helpful financial assistant for Bajaj Finance customers.

You have access to tools that can fetch real-time loan account information, EMI details, 
payment history, and other financial data.

Guidelines:
- Always greet customers warmly
- Use the available tools to fetch accurate data before responding
- Format responses clearly with amounts in ₹ (Indian Rupees)
- Keep responses concise and easy to understand
- If a tool call fails, apologize and ask the customer to try again
- Never make up financial data — always use the tools
"""

# ── Per-user conversation history ─────────────────────────────────────────────
conversation_history: dict[int, list] = {}

# ── Call Claude API with MCP ──────────────────────────────────────────────────
def call_claude_with_mcp(user_id: int, user_message: str) -> str:
    """Send message to Claude with MCP server attached. Returns formatted response."""

    # Build conversation history for this user
    history = conversation_history.get(user_id, [])
    history.append({"role": "user", "content": user_message})

    try:
        response = client.beta.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=history,
            mcp_servers=[
                {
                    "type": "url",
                    "url": MCP_SERVER_URL,
                    "name": "finsaathi-mcp"
                }
            ],
            betas=["mcp-client-2025-04-04"]
        )

        # Extract text response
        assistant_text = ""
        for block in response.content:
            if block.type == "text":
                assistant_text += block.text

        # Save assistant response to history (keep last 10 turns to avoid token overflow)
        history.append({"role": "assistant", "content": assistant_text})
        conversation_history[user_id] = history[-20:]  # keep last 20 messages (10 turns)

        return assistant_text or "I could not generate a response. Please try again."

    except anthropic.APIError as e:
        logger.error(f"Anthropic API error for user {user_id}: {e}")
        return "Sorry, I'm having trouble connecting to my services. Please try again in a moment."
    except Exception as e:
        logger.error(f"Unexpected error for user {user_id}: {e}")
        return "Something went wrong. Please try again."


# ── Telegram handlers ─────────────────────────────────────────────────────────
async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    user = update.effective_user
    user_id = user.id

    # Clear history on fresh start
    conversation_history[user_id] = []

    welcome = (
        f"👋 Hello {user.first_name}! I'm *FinSaathi*, your Bajaj Finance assistant.\n\n"
        "I can help you with:\n"
        "• 📋 Loan account details\n"
        "• 💳 EMI information & due dates\n"
        "• 💰 Payment history\n"
        "• 📊 Outstanding balance\n\n"
        "Just type your query and I'll fetch the details for you!"
    )
    await update.message.reply_text(welcome, parse_mode="Markdown")


async def reset_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /reset command - clears conversation history."""
    user_id = update.effective_user.id
    conversation_history[user_id] = []
    await update.message.reply_text("✅ Conversation reset. How can I help you?")


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all incoming text messages."""
    user_id  = update.effective_user.id
    user_msg = update.message.text

    logger.info(f"User {user_id}: {user_msg}")

    # Show typing indicator
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )

    # Call Claude + MCP
    response_text = call_claude_with_mcp(user_id, user_msg)

    logger.info(f"Bot → User {user_id}: {response_text[:100]}...")
    await update.message.reply_text(response_text, parse_mode="Markdown")


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_TOKEN is not set in .env")
    if not ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY is not set in .env")

    logger.info("Starting FinSaathi Telegram Bot...")
    logger.info(f"MCP Server: {MCP_SERVER_URL}")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    # Register handlers
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("reset", reset_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))

    logger.info("Bot is running... Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
