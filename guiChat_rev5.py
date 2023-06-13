#!/usr/bin/python3
import wx
from utilityPrompts import UtilityPrompts
import yaml
import openai
import logging, os, sys
import inspect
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

    def generateMultipleResponses(self, prompt, num_requests):
        with ThreadPoolExecutor() as executor:
            futures = [executor.submit(self.generateResponse, prompt) for _ in range(num_requests)]
            responses = [future.result() for future in as_completed(futures)]
        return responses



class ChatFrame(wx.Frame):
    def __init__(self, parent, title, size):
        super(ChatFrame, self).__init__(parent, title=title, size=size)
        self.panel = wx.Panel(self)

        # Create a top-level horizontal box sizer
        self.top_level_box = wx.BoxSizer(wx.HORIZONTAL)

        self.utility_prompts = UtilityPrompts()
        self.init_utility_buttons()
        self.top_level_box.Add(self.left_box, proportion=0, flag=wx.EXPAND|wx.ALL, border=10)

        # Create a right region box sizer to hold the chat window and input prompt
        self.right_region_box = wx.BoxSizer(wx.VERTICAL)
        self.splitter = wx.SplitterWindow(self.panel, style=wx.SP_LIVE_UPDATE)
        self.splitter.SetMinimumPaneSize(100)

        self.upper_box = wx.BoxSizer(wx.HORIZONTAL)
        self.lower_box = wx.BoxSizer(wx.HORIZONTAL)

        self.init_text_ctrl()
        self.init_prompt_ctrl()
        self.init_toolbar()
        self.init_submit_buttons()

        self.splitter.SplitHorizontally(self.text_ctrl, self.prompt_ctrl_panel)
        self.right_region_box.Add(self.splitter, proportion=1, flag=wx.EXPAND|wx.ALL, border=10)
        self.right_region_box.Add(self.lower_box, proportion=0, flag=wx.ALIGN_CENTER_HORIZONTAL|wx.ALL, border=10)
        
        # Add the right region box sizer to the top-level box sizer
        self.top_level_box.Add(self.right_region_box, proportion=1, flag=wx.EXPAND)

        self.panel.SetSizer(self.top_level_box)
        self.Show()
    '''
    def __init__(self, parent, title, size):
        super(ChatFrame, self).__init__(parent, title=title, size=size)
        self.panel = wx.Panel(self)
        self.splitter = wx.SplitterWindow(self.panel, style=wx.SP_LIVE_UPDATE)
        self.splitter.SetMinimumPaneSize(100)
        self.box = wx.BoxSizer(wx.VERTICAL)

        self.utility_prompts = UtilityPrompts()
        self.init_utility_buttons()
        self.box.Add(self.left_box, proportion=0, flag=wx.EXPAND|wx.ALL, border=10)

        self.upper_box = wx.BoxSizer(wx.HORIZONTAL)
        self.lower_box = wx.BoxSizer(wx.HORIZONTAL)

        self.init_text_ctrl()
        self.init_prompt_ctrl()
        self.init_toolbar()
        self.init_submit_buttons()

        self.splitter.SplitHorizontally(self.text_ctrl, self.prompt_ctrl_panel)
        self.upper_box.Add(self.splitter, proportion=1, flag=wx.EXPAND|wx.ALL, border=10)
        self.box.Add(self.upper_box, proportion=1, flag=wx.EXPAND)
        self.box.Add(self.lower_box, proportion=0, flag=wx.ALIGN_CENTER_HORIZONTAL|wx.ALL, border=10)
        self.panel.SetSizer(self.box)
        self.Show()
    '''
    def init_text_ctrl(self):
        self.text_ctrl = wx.TextCtrl(self.splitter, style=wx.TE_MULTILINE|wx.TE_READONLY|wx.TE_RICH2)
        self.text_ctrl.SetBackgroundColour(wx.WHITE)
        self.text_ctrl.SetForegroundColour(wx.BLACK)
        self.text_ctrl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))

    def init_prompt_ctrl(self):
        self.prompt_ctrl_panel = wx.Panel(self.splitter)
        self.prompt_ctrl_box = wx.BoxSizer(wx.VERTICAL)
        self.prompt_ctrl = wx.TextCtrl(self.prompt_ctrl_panel, style=wx.TE_MULTILINE|wx.TE_PROCESS_ENTER|wx.TE_RICH2)
        self.prompt_ctrl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        self.prompt_ctrl.SetBackgroundColour(wx.WHITE)
        self.prompt_ctrl.SetForegroundColour(wx.BLACK)
        self.prompt_ctrl_box.Add(self.prompt_ctrl, proportion=1, flag=wx.EXPAND|wx.ALL, border=10)
        self.prompt_ctrl_panel.SetSizer(self.prompt_ctrl_box)

    def init_toolbar(self):
        self.toolbar_panel = wx.Panel(self.prompt_ctrl_panel)
        self.toolbar_box = wx.BoxSizer(wx.HORIZONTAL)
        self.prompt_toolbar = wx.ToolBar(self.toolbar_panel)
        self.undo_tool = self.prompt_toolbar.AddTool(wx.ID_UNDO, 'Undo', wx.ArtProvider.GetBitmap(wx.ART_UNDO, wx.ART_TOOLBAR, wx.Size(16, 16)))
        self.cut_tool = self.prompt_toolbar.AddTool(wx.ID_CUT, 'Cut', wx.ArtProvider.GetBitmap(wx.ART_CUT, wx.ART_TOOLBAR, wx.Size(16, 16)))
        self.copy_tool = self.prompt_toolbar.AddTool(wx.ID_COPY, 'Copy', wx.ArtProvider.GetBitmap(wx.ART_COPY, wx.ART_TOOLBAR, wx.Size(16, 16)))
        self.paste_tool = self.prompt_toolbar.AddTool(wx.ID_PASTE, 'Paste', wx.ArtProvider.GetBitmap(wx.ART_PASTE, wx.ART_TOOLBAR, wx.Size(16, 16)))
        self.prompt_toolbar.Realize()
        self.toolbar_box.Add(self.prompt_toolbar, proportion=1, flag=wx.EXPAND|wx.ALL, border=10)
        self.toolbar_panel.SetSizer(self.toolbar_box)
        self.prompt_ctrl_box.Insert(0, self.toolbar_panel, proportion=0, flag=wx.EXPAND|wx.LEFT|wx.RIGHT|wx.TOP, border=10)

    def init_submit_buttons(self):
        self.submit_btn = wx.Button(self.panel, label='Submit')
        self.lower_box.Add(self.submit_btn, proportion=0, flag=wx.ALIGN_CENTER|wx.ALL, border=10)
        self.submit_multi_btn = wx.Button(self.panel, label='Submit Multi')
        self.number_input = wx.SpinCtrl(self.panel, min=1, initial=1)
        self.lower_box.Add(self.submit_multi_btn, proportion=0, flag=wx.ALIGN_CENTER|wx.ALL, border=10)
        self.lower_box.Add(self.number_input, proportion=0, flag=wx.ALIGN_CENTER|wx.ALL, border=10)
        self.bind_events()

    def bind_events(self):
        self.prompt_ctrl.Bind(wx.EVT_TEXT_ENTER, self.on_submit)
        self.prompt_ctrl.Bind(wx.EVT_CHAR_HOOK, self.on_key_down)
        self.submit_btn.Bind(wx.EVT_BUTTON, self.on_submit)
        self.submit_multi_btn.Bind(wx.EVT_BUTTON, self.on_submit_multi)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_undo, self.undo_tool)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_cut, self.cut_tool)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_copy, self.copy_tool)
        self.prompt_toolbar.Bind(wx.EVT_TOOL, self.on_paste, self.paste_tool)

    def on_key_down(self, event):
        key_code = event.GetKeyCode()
        if key_code == wx.WXK_RETURN:
            if event.ShiftDown():
                self.prompt_ctrl.WriteText('\n')
            else:
                self.on_submit(event)
        else:
            event.Skip()

    def on_submit(self, event):
        prompt = self.prompt_ctrl.GetValue()
        self.prompt_ctrl.SetValue("")
        response = gpt.generateResponse(prompt)
        self.text_ctrl.AppendText("You: " + prompt + "\n")
        self.text_ctrl.AppendText("ChatGPT: " + response + "\n\n")

    def on_submit_multi(self, event):
        prompt = self.prompt_ctrl.GetValue()
        self.prompt_ctrl.SetValue("")
        num_requests = self.number_input.GetValue()
        responses = gpt.generateMultipleResponses(prompt, num_requests)
        for i, response in enumerate(responses):
            self.text_ctrl.AppendText(f"You ({i + 1}): {prompt}\n")
            self.text_ctrl.AppendText(f"ChatGPT ({i + 1}): {response}\n\n")

    def on_undo(self, event):
        self.prompt_ctrl.Undo()

    def on_cut(self, event):
        self.prompt_ctrl.Cut()

    def on_copy(self, event):
        self.prompt_ctrl.Copy()

    def on_paste(self, event):
        self.prompt_ctrl.Paste()

    def init_utility_buttons(self):
        self.left_box = wx.BoxSizer(wx.VERTICAL)
        for method_name, method in inspect.getmembers(self.utility_prompts, predicate=inspect.ismethod):
            btn = wx.Button(self.panel, label=method_name)
            self.left_box.Add(btn, proportion=0, flag=wx.EXPAND|wx.ALL, border=5)
            btn.Bind(wx.EVT_BUTTON, lambda event, method=method: self.on_utility_button_click(event, method))

    def on_utility_button_click(self, event, method):
        dialog = self.create_utility_dialog(method)
        if dialog.ShowModal() == wx.ID_OK:
            parameter_values = dialog.get_parameter_values()
            output = method(*parameter_values)
            self.prompt_ctrl.SetValue(output)
            self.on_submit(event)
        dialog.Destroy()

    def create_utility_dialog(self, method):
        method_parameters = inspect.signature(method).parameters
        dialog = wx.Dialog(self, title=method.__name__, style=wx.DEFAULT_DIALOG_STYLE|wx.RESIZE_BORDER)
        dialog.SetSize((300, len(method_parameters) * 50 + 100))
        sizer = wx.BoxSizer(wx.VERTICAL)

        parameter_inputs = {}
        for parameter_name in method_parameters:
            box = wx.BoxSizer(wx.HORIZONTAL)
            box.Add(wx.StaticText(dialog, label=parameter_name), flag=wx.ALL|wx.ALIGN_CENTER_VERTICAL, border=5)
            input_ctrl = wx.TextCtrl(dialog)
            box.Add(input_ctrl, proportion=1, flag=wx.EXPAND|wx.ALL, border=5)
            parameter_inputs[parameter_name] = input_ctrl
            sizer.Add(box, flag=wx.EXPAND)

        buttons = dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        sizer.Add(buttons, flag=wx.EXPAND|wx.ALL, border=5)

        dialog.SetSizer(sizer)
        dialog.Layout()
        dialog.parameter_inputs = parameter_inputs
        dialog.get_parameter_values = lambda: [input_ctrl.GetValue() for input_ctrl in dialog.parameter_inputs.values()]

        return dialog

if __name__ == '__main__':
    with open('config.yaml', 'r') as file:
        config = yaml.safe_load(file)
    openai.api_key = config['openai']['api_key']
    engine = config['openai']['engine']
    max_tokens = config['openai']['max_tokens']
    temperature = config['openai']['temperature']
    gpt = GPTAPIClient('config.yaml')
    app = wx.App()
    frame = ChatFrame(None, title='Chat with ChatGPT', size=(600, 800))
    app.MainLoop()

