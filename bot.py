import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# --- CONFIGURATION ---
# Replace "YOUR_API_TOKEN_HERE" with your bot's token
TOKEN = "8567124124:AAG5GqemT9NcI5PMLrJdnSVnRXUcRfASkOY" 

# Replace 123456789 with your own numerical CHAT_ID
OWNER_ID = 6865169458           
# ---------------------

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# This function runs when a user sends /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a welcome message when the /start command is issued."""
    await update.message.reply_text(
        "Hello! 👋\n\n"
        "Send me any message, and I will forward it directly to my owner. "
        "They can reply back to you through me."
    )

# This function handles messages FROM ALL OTHER USERS
async def forward_to_owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Forward messages from other users to the owner and store user's ID."""
    
    # Don't forward messages from the owner
    if update.message.from_user.id == OWNER_ID:
        return

    try:
        # Forward the user's message to the owner (you)
        forwarded_msg = await context.bot.forward_message(
            chat_id=OWNER_ID,
            from_chat_id=update.message.chat_id,
            message_id=update.message.message_id
        )
        
        # --- THIS IS THE NEW PART ---
        # We store a "map" of {forwarded_message_id: original_user_id}
        # This lets us find the user even if they have privacy settings on
        if 'user_map' not in context.bot_data:
            context.bot_data['user_map'] = {}
        
        # Store the original user's ID using the new message's ID as the key
        context.bot_data['user_map'][forwarded_msg.message_id] = update.message.from_user.id
        # --- END OF NEW PART ---

    except Exception as e:
        logger.error(f"Error forwarding message: {e}")
        await update.message.reply_text(
            "Sorry, I couldn't forward your message to the owner. Please try again."
        )

# This function handles replies FROM THE OWNER
async def handle_owner_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle messages from the owner that are replies."""
    
    # Check if the message is from the owner AND is a reply
    if update.message.from_user.id == OWNER_ID and update.message.reply_to_message:
        
        original_message = update.message.reply_to_message
        
        # --- THIS IS THE UPDATED PART ---
        # We check our 'user_map' to find the original user's ID
        if 'user_map' in context.bot_data and original_message.message_id in context.bot_data['user_map']:
            
            # Get the original user's ID from our map
            original_user_id = context.bot_data['user_map'][original_message.message_id]
            
            try:
                # Send the owner's reply text to the original user
                await context.bot.send_message(
                    chat_id=original_user_id,
                    text=update.message.text
                )
                
                # Confirm to the owner that the reply was sent
                await update.message.reply_text("✅ Reply sent successfully.")
                
                # Optional: remove from map after replying
                del context.bot_data['user_map'][original_message.message_id]
                
            except Exception as e:
                logger.error(f"Error sending reply: {e}")
                await update.message.reply_text(f"Could not send reply. Error: {e}")
        else:
            # This happens if the bot was restarted or can't find the ID
            await update.message.reply_text(
                "Cannot reply. I don't recognize the message you're replying to. "
                "Please ask the user to send a new message."
            )
        # --- END OF UPDATED PART ---

# This function handles any errors
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Log Errors caused by Updates."""
    logger.warning(f'Update "{update}" caused error "{context.error}"')

# This is the main part that starts the bot
def main():
    """Start the bot."""
    print("Bot is starting with NEW logic...")

    # Create the Application and pass it your bot's token.
    application = Application.builder().token(TOKEN).build()

    # --- Register Handlers ---
    
    # 1. The /start command (Automation)
    application.add_handler(CommandHandler("start", start))

    # 2. Handler for the owner's replies
    application.add_handler(MessageHandler(
        filters.REPLY & filters.User(user_id=OWNER_ID),
        handle_owner_reply
    ))

    # 3. Handler for all other text messages from any user
    application.add_handler(MessageHandler(
        filters.TEXT & (~filters.COMMAND) & (~filters.User(user_id=OWNER_ID)),
        forward_to_owner
    ))

    # 4. Error handler
    application.add_error_handler(error_handler)

    # --- Start the Bot ---
    print("Bot is polling for updates...")
    application.run_polling()

# Run the main() function when the script is executed
if __name__ == "__main__":
    main()