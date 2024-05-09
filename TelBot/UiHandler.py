import logging
import datetime
from telegram import Update
from telegram.ext import ContextTypes

class UiHandler:
    def __init__(self):
        # Logging setup
        self.log_file = "tb_ui_handler.log"
        self.logger = logging.getLogger("TB_UiHandler")
        self.logger.setLevel(logging.ERROR)
        
        # Create file if it doesn't exist
        open(self.log_file, 'a').close()
        
        # Check if file handler is already added
        if not self.logger.handlers:
            file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
            file_handler.setLevel(logging.ERROR)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
            
            # Add stream handler that outputs messages to console
            stream_handler = logging.StreamHandler()
            stream_handler.setLevel(logging.ERROR)
            stream_handler.setFormatter(formatter)
            self.logger.addHandler(stream_handler)

    def disable_stream_handler(self):
        """
        Disables console logging.
        """
        for handler in self.logger.handlers:
            if isinstance(handler, logging.StreamHandler):
                self.logger.removeHandler(handler)

    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Button click handler (if inline buttons are used).
        :param update:
        :param context:
        :return:
        """
        query = update.callback_query
        await query.answer()
        
        # Callback logic would go here
        pass





