import os
import logging
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import filters, CommandHandler, ContextTypes, MessageHandler, \
    ConversationHandler, ApplicationBuilder
from dotenv import load_dotenv

from TelBot.CallHandler import CallHandler
from TelBot.UiHandler import UiHandler
from TelBot import DataStorage

# Load environment variables
load_dotenv()

# Initialize Handlers
call_handler = CallHandler()
uí_handler = UiHandler()

# Telegram Bot Token
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Logging configuration
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
# Set logging level for httpx to WARNING to reduce noise
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Sends a welcome message to the user.
    :param update: Update object with message data.
    :param context: Context object.
    """
    await context.bot.send_message(chat_id=update.effective_chat.id, text="Hello, my name is FORT!")


async def passauth(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Initial authorization function. Checks whitelist and requests password.
    :param update: Update object.
    :param context: Context object.
    :return: Next conversation state.
    """
    # Initialize variables once per session
    if not context.chat_data.get('INITIALIZED'):
        await call_handler.initialize_variables(update, context)
    
    user_id = update.effective_user.id
    authorized_users = context.bot_data.get('AUTHORIZED_USERS') 

    # Check if user is already authorized
    if str(user_id) not in authorized_users:
        # Check if user is in whitelist
        if str(user_id) in DataStorage.WHITE_LIST:
            await update.message.reply_text('Please enter the password', reply_markup=ReplyKeyboardRemove())
            return DataStorage.PASS_STATE
        else:
            await update.message.reply_text('Sorry, you are not on the list', reply_markup=ReplyKeyboardRemove())
            return ConversationHandler.END
    else:
        await update.message.reply_text('You are already authorized')
        return ConversationHandler.END


async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Echo function (debug).
    """
    await context.bot.send_message(chat_id=update.effective_chat.id, text=update.message.text)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Help command for authorized users. Attempts to reboot/reset state.
    :param update: Update object.
    :param context: Context object.
    """
    user_id = update.effective_user.id
    authorized_users = context.bot_data.get('AUTHORIZED_USERS')
    
    if str(user_id) in authorized_users:
        await call_handler.reboot(update, context)
        return DataStorage.WORKING_STATE


if __name__ == '__main__':
    if not TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN not found in environment variables.")
        exit(1)

    application = ApplicationBuilder().token(TOKEN).build()

    start_handler = CommandHandler('start', start)
    application.add_handler(start_handler)

    # Conversation Handler for authentication and main menu interaction
    conversation_handler = ConversationHandler(
        entry_points=[CommandHandler('passauth', passauth)],

        states={
            # Auth State
            DataStorage.AUTH_STATE: [CommandHandler('passauth', passauth)],
            
            # Password Input
            DataStorage.PASS_STATE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND & filters.REPLY, call_handler.password)],
            
            # Main Menu
            DataStorage.WORKING_STATE: [MessageHandler(filters.Regex('^Купить$|^Продать$|^Продать по Trans..$|'
                                                                  '^Запустить$|^Остановить$|^Показать текущие потоки$|^Запросить баланс SOL$'
                                                                     '^Настройки$|'), call_handler.bh_start_menu)],

            # Buy Token Input State
            DataStorage.INPUT_BUY_TOKEN_STATE: [MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY,
                                                            call_handler.input_buy_token)],
            
            # Buy Token Menu (Percentage)
            DataStorage.BUY_TOKEN_STATE: [MessageHandler(filters.Regex('^5%$|^10%$|'
                                                                       '^15%$|^25%$|^50%$|'
                                                                       '^75%$|^<- назад$'), call_handler.bh_buy_token_menu)],
            
            # Sell Token Input
            DataStorage.INPUT_SELL_TOKEN_STATE:[MessageHandler(filters.TEXT | filters.Regex('^<- назад$'), call_handler.input_sell_token)],

            # Sell Token by Transaction Input
            DataStorage.INPUT_SELL_TOKEN_TRANS_STATE: [MessageHandler(filters.TEXT | filters.Regex('^<- назад$'), call_handler.sell_token_of_transaction_thread)],

            # Settings Menu
            DataStorage.SETTING_STATE: [MessageHandler(filters.Regex('^Количество потоков$|^Ликвидность$|'
                                                                       '^Процент автопродажи, когда цена достигнет$|^Процент на автопокупку, от баланса|^Минимальное максимальное время$|'
                                                                       '^Кошелек$|^Узел RPC$|^<- назад$'), call_handler.bh_setting_menu)],

            # Thread Count Input
            DataStorage.INPUT_COUNT_THREAD: [MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY, call_handler.input_count_threading)],

            # Liquidity Input
            DataStorage.INPUT_LIQUIDITY_SOL: [
                MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY, call_handler.input_liquidity_sol)],

            # Autosell Percentage Input
            DataStorage.INPUT_PROCENT_AUTOSELL: [
                MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY, call_handler.input_procent_autosell)],

            # Autobuy Percentage Input
            DataStorage.INPUT_PROCENT_AUTOBUY: [
                MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY, call_handler.input_procent_autobuy)],

            # Time Limit Input
            DataStorage.INPUT_MIN_MAX_TIME: [
                MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY, call_handler.input_min_max_time)],

            # Payer Key Input
            DataStorage.INPUT_PAYER_KEY: [
                MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY, call_handler.input_payer_key)],

            # RPC URL Input
            DataStorage.INPUT_RPC: [
                MessageHandler(filters.TEXT | ~filters.COMMAND | filters.REPLY, call_handler.input_rpc)],
        },

        fallbacks=[CommandHandler('help', help_command)],
    )

    application.add_handler(conversation_handler)
    application.run_polling()
