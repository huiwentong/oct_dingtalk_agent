# !/usr/bin/env python

import argparse
import logging
from dingtalk_stream import AckMessage
import dingtalk_stream
import socket
from utils import utils_tools
from pprint import pprint

def setup_logger():
    logger = logging.getLogger()
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter('%(asctime)s %(name)-8s %(levelname)-8s %(message)s [%(filename)s:%(lineno)d]'))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def define_options():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--client_id', dest='client_id', required=True,
        help='app_key or suite_key from https://open-dev.digntalk.com'
    )
    parser.add_argument(
        '--client_secret', dest='client_secret', required=True,
        help='app_secret or suite_secret from https://open-dev.digntalk.com'
    )
    options = parser.parse_args()
    return options


class CalcBotHandler(dingtalk_stream.ChatbotHandler):
    def __init__(self, logger: logging.Logger = None, test=False):
        super(dingtalk_stream.ChatbotHandler, self).__init__()
        if logger:
            self.logger = logger
        self.test = test

    async def process(self, callback: dingtalk_stream.CallbackMessage):
        incoming_message = dingtalk_stream.ChatbotMessage.from_dict(callback.data)
        expression = incoming_message.text.content.strip()

        if not self.test:
            to_server = {
                'message': expression.encode('utf-8'),
                'sender_id': incoming_message.to_dict().get('senderStaffId', ''),
                'sender_name': incoming_message.to_dict().get('senderNick', '')
            }

            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect(('127.0.0.1', utils_tools.get_socket_port()))
            client.send(str(to_server).encode('utf-8'))
            response = client.recv(utils_tools.get_max_socket_byte()).decode('utf-8')
            print(f"Server 回复: {response}")
            client.close()

            self.reply_text(response, incoming_message)
        else:
            pprint(callback.headers.to_dict())
            pprint(incoming_message.to_dict())

        return AckMessage.STATUS_OK, 'OK'

def main(test=False):
    logger = setup_logger()
    credential = dingtalk_stream.Credential(**utils_tools.get_robot_info())
    client = dingtalk_stream.DingTalkStreamClient(credential)
    client.register_callback_handler(dingtalk_stream.chatbot.ChatbotMessage.TOPIC, CalcBotHandler(logger, test=test))
    client.start_forever()


if __name__ == '__main__':
    main()