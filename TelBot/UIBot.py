import datetime
import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes

from TelBot.DataStorage import ROOT_LIST


class UIBot:
    def __init__(self):
        # Logging setup
        self.log_file = "tb_ui_bot.log"
        self.logger = logging.getLogger("TB_UIBot")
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

    def keyboard_start_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Returns the main menu keyboard.
        :param update:
        :param context:
        :return:
        """
        try:
            user_id = update.effective_user.id
            authorized_users = context.bot_data.get('AUTHORIZED_USERS')

            if str(user_id) in authorized_users:
                if str(user_id) in ROOT_LIST:
                    reply_keyboard = [["Купить", "Продать"],
                                      ["Продать по Trans.."],
                                      ["Запустить", "Остановить"],
                                      ["Показать текущие потоки"],
                                      ['Запросить баланс SOL'],
                                      ['Настройки']
                                      ]
                else:
                    reply_keyboard = [["Купить", "Продать"],
                                      ["Продать по Trans.."],
                                      ["Показать текущие потоки"],
                                      ['Запросить баланс SOL'],
                                      ['Настройки']
                                      ]

                markup = ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=False, resize_keyboard=True)
                return markup

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error in keyboard_start_menu: {e}")

    def keyboard_setting(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Returns the settings menu keyboard.
        :param update:
        :param context:
        :return:
        """
        try:
            user_id = update.effective_user.id
            authorized_users = context.bot_data.get('AUTHORIZED_USERS')

            if str(user_id) in authorized_users:
                reply_keyboard = [["Количество потоков", "Ликвидность"],
                                  ["Процент автопродажи, когда цена достигнет"],
                                  ["Процент на автопокупку, от баланса"],
                                  ['Минимальное максимальное время'],
                                  ['Кошелек', "Узел RPC"],
                                  ['<- назад']
                                  ]

                markup = ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=False, resize_keyboard=True)
                return markup

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error in keyboard_setting: {e}")

    def keyboard_buy_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Returns the buy token menu keyboard.
        :param update:
        :param context:
        :return:
        """
        try:
            user_id = update.effective_user.id
            authorized_users = context.bot_data.get('AUTHORIZED_USERS')

            if str(user_id) in authorized_users:
                reply_keyboard = [["5%", "10%", "15%"],
                                  ["25%", "50%", "75%"],
                                  ['<- назад']
                                  ]

                markup = ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=False, resize_keyboard=True)
                return markup

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error in keyboard_buy_token: {e}")

    def keyboard_back(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Returns the back button keyboard.
        :param update:
        :param context:
        :return:
        """
        try:
            user_id = update.effective_user.id
            authorized_users = context.bot_data.get('AUTHORIZED_USERS')

            if str(user_id) in authorized_users:
                reply_keyboard = [['<- назад']]

                markup = ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=False, resize_keyboard=True)
                return markup

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error in keyboard_back: {e}")