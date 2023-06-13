#!/usr/bin/python3
import wx
import yaml
import openai
import logging, os, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

# Get the current script directory
script_dir = os.path.dirname(os.path.abspath(__file__))

# Set up the logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


# Create a file handler to write logs to a file in the same directory as the script
file_handler = logging.FileHandler(os.path.join(script_dir, 'chatGUI.log'))

class UnixTimeStampFormatter(logging.Formatter):
    def formatTime(self, record, datefmt = None):
        return "{0:.6f}".format(record.created)

file_handler.setFormatter(UnixTimeStampFormatter("%(asctime)s %(levelname)-5.5s [%(name)s] %(message)s"))
logging.getLogger().setLevel(logging.DEBUG)
logging.getLogger().addHandler(file_handler)

# Write a sample log line
logger.info('=================================================================================')
logger.info('== Program Start ================================================================')
logger.info('=================================================================================')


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


class ChatFrame(wx.Frame):
    def __init__(self, parent, title, size):
        print("you are here 10")
        super(ChatFrame, self).__init__(parent, title=title, size=size)
        self.panel = wx.Panel(self)
        self.box = wx.BoxSizer(wx.VERTICAL)

        print("you are here 11")
        self.text_ctrl = wx.TextCtrl(self.panel, style=wx.TE_MULTILINE|wx.TE_READONLY)
        self.text_ctrl.SetBackgroundColour(wx.WHITE)
        self.text_ctrl.SetForegroundColour(wx.BLACK)
        self.text_ctrl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        self.box.Add(self.text_ctrl, proportion=1, flag=wx.EXPAND|wx.ALL, border=10)

        self.prompt_ctrl = wx.TextCtrl(self.panel, style=wx.TE_MULTILINE|wx.TE_PROCESS_ENTER)
        self.prompt_ctrl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        self.prompt_ctrl.SetBackgroundColour(wx.WHITE)
        self.prompt_ctrl.SetForegroundColour(wx.BLACK)

        print("you are here 12")
        self.prompt_toolbar = wx.ToolBar(self.panel)
        undo_tool = self.prompt_toolbar.AddTool(wx.ID_UNDO, 'Undo', wx.ArtProvider.GetBitmap(wx.ART_UNDO, wx.ART_TOOLBAR, wx.Size(16, 16)))
        cut_tool = self.prompt_toolbar.AddTool(wx.ID_CUT, 'Cut', wx.ArtProvider.GetBitmap(wx.ART_CUT, wx.ART_TOOLBAR, wx.Size(16, 16)))
        copy_tool = self.prompt_toolbar.AddTool(wx.ID_COPY, 'Copy', wx.ArtProvider.GetBitmap(wx.ART_COPY, wx.ART_TOOLBAR, wx.Size(16, 16)))
        paste_tool = self.prompt_toolbar.AddTool(wx.ID_PASTE, 'Paste', wx.ArtProvider.GetBitmap(wx.ART_PASTE, wx.ART_TOOLBAR, wx.Size(16, 16)))
        self.prompt_toolbar.Realize()
        self.box.Add(self.prompt_toolbar, proportion=0, flag=wx.EXPAND|wx.LEFT|wx.RIGHT|wx.TOP, border=10)
        self.box.Add(self.prompt_ctrl, proportion=1, flag=wx.EXPAND|wx.LEFT|wx.RIGHT|wx.BOTTOM, border=10)

        self.submit_btn = wx.Button(self.panel, label='Submit')
        self.box.Add(self.submit_btn, proportion=0, flag=wx.ALIGN_CENTER|wx.ALL, border=10)

        print("you are here 13")
        self.panel.SetSizer(self.box)
        self.prompt_ctrl.Bind(wx.EVT_TEXT_ENTER, self.on_submit)
        self.submit_btn.Bind(wx.EVT_BUTTON, self.on_submit)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_undo, undo_tool)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_cut, cut_tool)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_copy, copy_tool)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_paste, paste_tool)
        print("you are here 15")
        self.Show()

    def on_submit(self, event):
        prompt = self.prompt_ctrl.GetValue()
        self.prompt_ctrl.Clear()
        response = gpt.generateResponse(prompt)
        self.text_ctrl.AppendText("You: " + prompt + "\n")
        self.text_ctrl.AppendText("ChatGPT: " + response + "\n\n")

    def on_undo(self, event):
        self.prompt_ctrl.Undo()

    def on_cut(self, event):
        self.prompt_ctrl.Cut()

    def on_copy(self, event):
        self.prompt_ctrl.Copy()

    def on_paste(self, event):
        self.prompt_ctrl.Paste()

if __name__ == '__main__':
    print("you are here 1")
    with open('config.yaml', 'r') as file:
        config = yaml.safe_load(file)
    print("you are here 2")
    openai.api_key = config['openai']['api_key']
    print("you are here 3")
    engine = config['openai']['engine']
    max_tokens = config['openai']['max_tokens']
    temperature = config['openai']['temperature']
    gpt = GPTAPIClient('config.yaml')
    print("you are here 4")
    app = wx.App()
    print("you are here 5")
    frame = ChatFrame(None, title='Chat with ChatGPT', size=(600, 800))
    print("you are here 6")
    app.MainLoop()
                
