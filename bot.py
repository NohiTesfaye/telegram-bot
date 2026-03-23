import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
    ContextTypes
)
import os
from datetime import datetime
from utils.image_processor import IDCardGenerator
import config

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# States for conversation
WAITING_FOR_FRONT, WAITING_FOR_PASSPORT, WAITING_FOR_BACK, WAITING_FOR_QR = range(4)

# User data storage
user_sessions = {}

class IDCardBot:
    def __init__(self):
        self.id_generator = IDCardGenerator()
        self.temp_dir = "temp_images/"
        os.makedirs(self.temp_dir, exist_ok=True)
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start command handler"""
        welcome_message = (
            "🆔 Welcome to Ethiopian Digital ID Card Bot!\n\n"
            "I'll help you create your complete ID card with photo and QR code.\n\n"
            "📋 *Steps:*\n"
            "1️⃣ Send me the FRONT template of your ID\n"
            "2️⃣ Send your PASSPORT photo\n"
            "3️⃣ Receive completed FRONT with photo\n"
            "4️⃣ Send the BACK template of your ID\n"
            "5️⃣ Send your QR code image\n"
            "6️⃣ Receive completed BACK with QR code\n\n"
            "Please send me the FRONT template image to begin."
        )
        
        # Create keyboard
        keyboard = [
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")],
            [InlineKeyboardButton("❓ Help", callback_data="help")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            welcome_message, 
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
        # Set conversation state
        return WAITING_FOR_FRONT
    
    async def handle_front_image(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle front template image"""
        user_id = update.effective_user.id
        
        if not update.message.photo:
            await update.message.reply_text("❌ Please send an image file.")
            return WAITING_FOR_FRONT
        
        # Download the image
        photo_file = await update.message.photo[-1].get_file()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        front_path = os.path.join(self.temp_dir, f"{user_id}_{timestamp}_front.jpg")
        await photo_file.download_to_drive(front_path)
        
        # Store in user session
        if user_id not in user_sessions:
            user_sessions[user_id] = {}
        user_sessions[user_id]['front_template'] = front_path
        
        await update.message.reply_text(
            "✅ Front template received!\n\n"
            "📸 Now please send me your **PASSPORT PHOTO** to place on the ID.",
            parse_mode='Markdown'
        )
        
        return WAITING_FOR_PASSPORT
    
    async def handle_passport_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle passport photo and generate front ID"""
        user_id = update.effective_user.id
        
        # Check if front template exists
        if user_id not in user_sessions or 'front_template' not in user_sessions[user_id]:
            await update.message.reply_text(
                "❌ Please send the front template first.\n"
                "Use /start to begin again."
            )
            return ConversationHandler.END
        
        if not update.message.photo:
            await update.message.reply_text("❌ Please send a passport photo.")
            return WAITING_FOR_PASSPORT
        
        # Send typing indicator
        await update.message.chat.send_action(action="upload_photo")
        
        # Download passport photo
        photo_file = await update.message.photo[-1].get_file()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        passport_path = os.path.join(self.temp_dir, f"{user_id}_{timestamp}_passport.jpg")
        await photo_file.download_to_drive(passport_path)
        
        # Generate front ID
        await update.message.reply_text("🔄 Generating your front ID with photo. Please wait...")
        
        try:
            # Generate front ID with photo
            output_filename = os.path.join(
                self.temp_dir, 
                f"front_result_{user_id}_{timestamp}.jpg"
            )
            
            # Call image processor to place photo on front
            success = await self.id_generator.place_photo_on_front(
                user_sessions[user_id]['front_template'],
                passport_path,
                output_filename
            )
            
            if success:
                # Send the generated front ID
                with open(output_filename, 'rb') as photo:
                    await update.message.reply_photo(
                        photo=photo,
                        caption="✅ **Front ID with photo is ready!** 🎉\n\n"
                                "Now please send me the **BACK template** of your ID.",
                        parse_mode='Markdown'
                    )
                
                # Store paths in session for later cleanup
                user_sessions[user_id]['passport'] = passport_path
                user_sessions[user_id]['front_result'] = output_filename

                # Clean up front template and passport photo
                try:
                    os.remove(user_sessions[user_id]['front_template'])
                    os.remove(passport_path)
                except:
                    pass
                
                return WAITING_FOR_BACK
            else:
                await update.message.reply_text(
                    "❌ Sorry, there was an error generating your front ID. Please try again with /start"
                )
                return ConversationHandler.END
                
        except Exception as e:
            logger.error(f"Error generating front ID: {e}")
            await update.message.reply_text(
                "❌ An error occurred. Please try again with /start"
            )
            return ConversationHandler.END
    
    async def handle_back_image(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle back template image"""
        user_id = update.effective_user.id
        
        if not update.message.photo:
            await update.message.reply_text("❌ Please send an image file.")
            return WAITING_FOR_BACK
        
        # Download back template
        photo_file = await update.message.photo[-1].get_file()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        back_path = os.path.join(self.temp_dir, f"{user_id}_{timestamp}_back.jpg")
        await photo_file.download_to_drive(back_path)
        
        # Store in user session
        user_sessions[user_id]['back_template'] = back_path
        
        await update.message.reply_text(
            "✅ Back template received!\n\n"
            "📱 Now please send me your **QR CODE** image to place on the back.",
            parse_mode='Markdown'
        )
        
        return WAITING_FOR_QR
    
    async def handle_qr_code(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle QR code and generate back ID"""
        user_id = update.effective_user.id
        
        # Check if back template exists
        if user_id not in user_sessions or 'back_template' not in user_sessions[user_id]:
            await update.message.reply_text(
                "❌ Please send the back template first.\n"
                "Use /start to begin again."
            )
            return ConversationHandler.END
        
        if not update.message.photo:
            await update.message.reply_text("❌ Please send a QR code image.")
            return WAITING_FOR_QR
        
        # Send typing indicator
        await update.message.chat.send_action(action="upload_photo")
        
        # Download QR code
        photo_file = await update.message.photo[-1].get_file()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        qr_path = os.path.join(self.temp_dir, f"{user_id}_{timestamp}_qr.jpg")
        await photo_file.download_to_drive(qr_path)

        # FIX 1: Store qr_path in session so cleanup can find it
        user_sessions[user_id]['qr'] = qr_path
        
        # Generate back ID
        await update.message.reply_text("🔄 Generating your back ID with QR code. Please wait...")
        
        try:
            # Generate back ID with QR code
            output_filename = os.path.join(
                self.temp_dir, 
                f"back_result_{user_id}_{timestamp}.jpg"
            )

            # FIX 2: Store back_result in session so cleanup can find it
            user_sessions[user_id]['back_result'] = output_filename
            
            # Call image processor to place QR on back
            success = await self.id_generator.place_qr_on_back(
                user_sessions[user_id]['back_template'],
                qr_path,
                output_filename
            )
            
            if success:
                # Send the generated back ID
                with open(output_filename, 'rb') as photo:
                    await update.message.reply_photo(
                        photo=photo,
                        caption="✅ **Back ID with QR code is ready!** 🎉\n\n"
                                "Your complete Ethiopian Digital ID Card has been created! 🇪🇹",
                        parse_mode='Markdown'
                    )
                
                # Ask what user wants to do next
                keyboard = [
                    [InlineKeyboardButton("🔄 Create Another ID", callback_data="new")],
                    [InlineKeyboardButton("❓ Help", callback_data="help")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    "What would you like to do next?",
                    reply_markup=reply_markup
                )
                
                # Clean up all files
                self.cleanup_user_files(user_id, include_all=True)
                
            else:
                await update.message.reply_text(
                    "❌ Sorry, there was an error generating your back ID. Please try again with /start"
                )
                
        except Exception as e:
            logger.error(f"Error generating back ID: {e}")
            await update.message.reply_text(
                "❌ An error occurred. Please try again with /start"
            )
        
        return ConversationHandler.END
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries"""
        query = update.callback_query
        await query.answer()
        
        user_id = update.effective_user.id
        
        if query.data == "new":
            # FIX 3: Clean up any existing session files before starting fresh
            self.cleanup_user_files(user_id, include_all=True)

            await query.message.reply_text(
                "Let's start over! Please send the FRONT template image."
            )
            return WAITING_FOR_FRONT
        
        elif query.data == "cancel":
            self.cleanup_user_files(user_id, include_all=True)
            await query.message.reply_text(
                "❌ Operation cancelled. Use /start to begin again."
            )
            return ConversationHandler.END
        
        elif query.data == "help":
            help_text = (
                "🆔 *Ethiopian Digital ID Card Bot Help*\n\n"
                "*How to use:*\n"
                "1. Send FRONT template of your ID\n"
                "2. Send your PASSPORT photo\n"
                "3. Receive completed FRONT\n"
                "4. Send BACK template of your ID\n"
                "5. Send your QR CODE image\n"
                "6. Receive completed BACK\n\n"
                "*Tips for best results:*\n"
                "• Use clear, well-lit images\n"
                "• Ensure templates are straight and not tilted\n"
                "• Passport photo should be on plain background\n"
                "• QR code should be clear and scannable\n\n"
                "*Commands:*\n"
                "/start - Begin new ID creation\n"
                "/cancel - Cancel current operation"
            )
            await query.message.reply_text(help_text, parse_mode='Markdown')
    
    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Cancel the conversation"""
        user_id = update.effective_user.id
        self.cleanup_user_files(user_id, include_all=True)
        await update.message.reply_text(
            "❌ Operation cancelled. Use /start to begin again."
        )
        return ConversationHandler.END
    
    def cleanup_user_files(self, user_id, include_all=False):
        """Clean up temporary files for a user"""
        if user_id in user_sessions:
            # FIX 4: Added 'back_result' to both cleanup lists
            if include_all:
                files_to_delete = [
                    'front_template', 'passport', 'front_result',
                    'back_template', 'qr', 'back_result'
                ]
            else:
                files_to_delete = [
                    'front_template', 'passport',
                    'back_template', 'qr'
                ]
            
            for key in files_to_delete:
                if key in user_sessions[user_id]:
                    try:
                        file_path = user_sessions[user_id][key]
                        if os.path.exists(file_path):
                            os.remove(file_path)
                            logger.info(f"Deleted {key} file: {file_path}")
                    except Exception as e:
                        logger.error(f"Error deleting {key} file: {e}")
            
            if include_all:
                del user_sessions[user_id]
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors"""
        logger.error(f"Update {update} caused error {context.error}")
        try:
            if update and update.effective_message:
                await update.effective_message.reply_text(
                    "❌ An error occurred. Please try again with /start"
                )
        except:
            pass

def main():
    """Main function to run the bot"""
    # Check for bot token
    if not hasattr(config, 'BOT_TOKEN') or not config.BOT_TOKEN:
        logger.error("BOT_TOKEN not found in config. Please set your bot token.")
        return
    
    # Create bot instance
    bot = IDCardBot()
    
    # Create application
    application = Application.builder().token(config.BOT_TOKEN).build()
    
    # Create conversation handler
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', bot.start)],
        states={
            WAITING_FOR_FRONT: [
                MessageHandler(filters.PHOTO, bot.handle_front_image),
                CallbackQueryHandler(bot.handle_callback, pattern="^(cancel|help)$")
            ],
            WAITING_FOR_PASSPORT: [
                MessageHandler(filters.PHOTO, bot.handle_passport_photo),
                CallbackQueryHandler(bot.handle_callback, pattern="^(cancel|help)$")
            ],
            WAITING_FOR_BACK: [
                MessageHandler(filters.PHOTO, bot.handle_back_image),
                CallbackQueryHandler(bot.handle_callback, pattern="^(cancel|help)$")
            ],
            WAITING_FOR_QR: [
                MessageHandler(filters.PHOTO, bot.handle_qr_code),
                CallbackQueryHandler(bot.handle_callback, pattern="^(cancel|help)$")
            ],
        },
        fallbacks=[
            CommandHandler('cancel', bot.cancel),
            CallbackQueryHandler(bot.handle_callback)
        ],
    )
    
    # Add handlers
    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(bot.handle_callback))
    application.add_error_handler(bot.error_handler)
    
    # Start the bot
    logger.info("Bot is starting...")
    print("🤖 Ethiopian Digital ID Bot is running! Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()