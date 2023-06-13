#!/usr/bin/python3
import os
import sys
import yaml
import openai
import pickle
import pickledb
import logging as logger
from concurrent.futures import ThreadPoolExecutor, as_completed
import curses
from curses import wrapper, panel

db = None
gpt_client = None
chat_window = None
input_window = None

class GPTAPIClient:
    def __init__(self, configFile):
        with open(configFile, 'r') as file:
            self.config = yaml.safe_load(file)

        openai.api_key = self.config['openai']['api_key']
        self.engine = self.config['openai']['engine']
        self.maxTokens = self.config['openai']['max_tokens']
        self.temperature = self.config['openai']['temperature']

    def generateResponse(self, prompt):
        logger.info("=Prompt================================")
        logger.info(prompt)
        logger.info("=======================================")
        print("=Prompt================================")
        print(prompt)
        print("=======================================")
        messages=[{"role": "user", "content": prompt}]
        
        response = openai.ChatCompletion.create(
            model=self.engine,
            messages=messages,
            #max_tokens=self.maxTokens,
            temperature=self.temperature
        )
        #print("DEBUG:" + response)
        r = response.choices[0].message.content.strip()
        logger.info("=Response==============================")
        logger.info(r)
        logger.info("=======================================")
        print("=Response==============================")
        print(r)
        print("=======================================")
        return r

    def generateMultipleResponses(self, prompt, num_requests):
        with ThreadPoolExecutor() as executor:
            futures = [executor.submit(self.generateResponse, prompt) for _ in range(num_requests)]
            responses = [future.result() for future in as_completed(futures)]
        return responses



def main(stdscr):
    global db, gpt_client, chat_window, input_window
    curses.start_color()
    curses.use_default_colors()
    curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)
    curses.curs_set(0)
    chat_window, input_window = setup_windows(stdscr)

    # Initialize colors
    for i in range(0, curses.COLORS):
        curses.init_pair(i + 1, i, -1)

    # Create chat history database
    db = pickledb.load('chat_history.db', False)

    # Initialize chat client
    configFile = 'config.yaml'
    gpt_client = GPTAPIClient(configFile)

    # Initialize main screen
    stdscr.clear()
    stdscr.refresh()

def create_window(height, width, y, x):
    win = curses.newwin(height, width, y, x)
    win.keypad(True)
    win.idlok(True)
    win.scrollok(True)
    return win

def create_panel(win):
    return panel.new_panel(win)

def setup_windows(stdscr):
    chat_height = curses.LINES - 4
    chat_width = curses.COLS - 2
    chat_window = create_window(chat_height, chat_width, 1, 1)
    chat_panel = create_panel(chat_window)

    input_height = 3
    input_width = curses.COLS - 2
    input_window = create_window(input_height, input_width, chat_height + 2, 1)
    input_panel = create_panel(input_window)

    draw_borders(stdscr)

    panel.update_panels()
    curses.doupdate()

    return chat_window, input_window



def draw_borders(stdscr):
    stdscr.border(0, 0, 0, 0, 0, 0, 0, 0)
    stdscr.hline(curses.LINES - 4, 1, curses.ACS_HLINE, curses.COLS - 2)
    stdscr.refresh()



def display_message(window, message, color_pair=1):
    window.addstr(message + "\n", curses.color_pair(color_pair))
    window.refresh()

def display_history(window, db):
    window.erase()
    for message in db.getall():
        content = db.get(message)
        role = content["role"]
        color_pair = 1 if role == "user" else 2
        display_message(window, content["content"], color_pair)
    window.refresh()

def handle_user_input(input_window, chat_window, db, gpt_client):
    input_window.erase()
    input_window.addstr(0, 0, "You: ", curses.color_pair(1))
    input_window.refresh()
    curses.echo()
    user_input = input_window.getstr(0, 5).decode("utf-8")
    curses.noecho()

    # Store and display user message
    db.set(user_input, {"role": "user", "content": user_input})
    db.dump()
    display_message(chat_window, "You: " + user_input, 1)

    # Generate GPT response
    gpt_response = gpt_client.generateResponse(user_input)

    # Store and display GPT response
    db.set(gpt_response, {"role": "gpt", "content": gpt_response})
    db.dump()
    display_message(chat_window, "GPT: " + gpt_response, 2)

def resize_windows(chat_window, input_window):
    chat_window.resize(curses.LINES - 3, curses.COLS)
    input_window.resize(3, curses.COLS)
    input_window.mvwin(curses.LINES - 3, 0)

def main_chat_loop(chat_window, input_window, db, gpt_client):
    while True:
        display_history(chat_window, db)
        handle_user_input(input_window, chat_window, db, gpt_client)

        # Handle terminal resize events
        ch = input_window.getch()
        if ch == curses.KEY_RESIZE:
            resize_windows(chat_window, input_window)
            curses.update_lines_cols()
            panel.update_panels()
            curses.doupdate()

if __name__ == "__main__":
    try:
        wrapper(main)
        main_chat_loop(chat_window, input_window, db, gpt_client)
    except KeyboardInterrupt:
        pass
        #sys.exit(0)

