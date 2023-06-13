#!/usr/bin/python3
import openai
import yaml
from copy import deepcopy
from inspect import cleandoc, getsource, getmodule, currentframe
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
import os
import time
import tiktoken
import json


MY_SOURCE = getsource(getmodule(currentframe()))

# for gpt-3.5-turbo
MODEL_MAX_TOKENS = 4096

# Get the current script directory
script_dir = os.path.dirname(os.path.abspath(__file__))

# Set up the logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Create a file handler to write logs to a file in the same directory as the script
file_handler = logging.FileHandler(os.path.join(script_dir, 'codeMaker.log'))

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


encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
def countTokens(text: str) -> int:
    """Returns the number of tokens in a text string."""
    num_tokens = len(encoding.encode(text))
    return num_tokens


    tokenizer = Tokenizer()
    tokens = tokenizer.tokenize(text)
    return len(tokens)

# Rev 2
class CodeMaker:
    def __init__(self):
        # identity prompt
        self.identityPrompt = cleandoc('''
        You are a talented developer who likes to impress with your coding skill, attention to detail, and the completeness of your work.
        ''')

        # style
        self.defaultStyle = cleandoc('''
        You always write complete code blocks. You write your explanations in the code comments, and you only output in the form of code blocks -- all of the text that you output should be inside of a single code block, with your thoughts as comments in the code. You Prefer camelCase to underscores whenever possible.
        ''')

        # assignment prelude
        self.assignmentPrelude = cleandoc('''
        Your assignment is as follows:
        ''')

    def technicalDesignDocumentPrompt(self, requirementsDoc):
        style = "You write clear, detailed technical design documents with a focus on module and file structure, classes, responsibilities, and abstract interfaces. You include explanations for each part of the system, while avoiding any implementation code."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following requirements:\n\n" \
                 + requirementsDoc + "\n\n" \
                 + "Design a system in the form of a detailed technical design document. Include the following information in your document:" \
                 + "\n\n- Module and file structure" \
                 + "\n- Classes with their respective responsibilities" \
                 + "\n- Overall interactions and dependencies between components" \
                 + "\n- A general description of program control flow" \
                 + "\n\nRemember not to write any implementation code, only stick to the TDD format."
        return prompt

    def extractImplementerInstructionsFromTDD(self, tdd, moduleName, interfaceDefinition):
        style = "You write clear, detailed technical design documents with a focus on module and file structure, classes, responsibilities, and abstract interfaces. You include explanations for each part of the system, while avoiding any implementation code."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following Techincal Design Document:\n\n" \
                 + tdd + "\n\n" \
                 + "And Given the following Interface definition:\n\n" \
                 + interfaceDefinition + "\n\n" \
                 + f"Please write detailed instructions for the implementor of the \"{moduleName}\" module. Include the following information in your document:" \
                 + "\n\n- Module file structure" \
                 + "\n- Classes with their respective responsibilities" \
                 + "\n- Instructions for implementing each method" \
                 + "\n- Overall interactions and dependencies between components" \
                 + "\n- A general description of program control flow" \
                 + f"\n\nRemember not to write any implementation code, only stick to the TDD format.  Please write the instructions only for the \"{moduleName}\" module, written for the implementor of this module, summarize the other modules, including only the minimal information needed for the implementer of the \"{moduleName}\" module, thanks!"
        return prompt

    def initialModuleImplementationPrompt(self, requirementsDoc, moduleName):
        context = "You are an AI language model trained to generate complete and working Python code based on a given technical design document. Your goal is to create concrete classes from the interfaces for each class in the assigned module. You should include fully implemented methods."
        prePrompt = context + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following Requirements:" \
                 + "\n\n" + requirementsDoc + "\n\n"\
                 + f"Provide a complete and working implementation of the \"{moduleName}\" module in Python. You are the developer assigned to this project. You must write out complete and working code, including the concrete subclasses. You have the skills and the knowledge to implement this without placholders.  You have the skill and knowledge to provide a full and working implementation.  Most importantly, you have the desire to impress me with the quality of your work and your attention to detail."
        return prompt

    def initialImplementationPrompt(self, requirementsDoc):
        style = self.defaultStyle
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following Requirements:" \
                 + "\n\n" + requirementsDoc + "\n\n"\
                 + "Provide a complete implementation in python."
        return prompt

    def summarizeCodePrompt(self, code):
        style = "You write clear and complete technical documentation, including summaries of functionality, documenting number and type of arguments and return values.  You provide an overall description of what the code does and how the parts interact in order to accomplish the goal."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following code:\n```\n" \
                 + "\n\n" + code + "\n```\n\n" \
                 + "Provide a detailed summary of the code"
        return prompt

    def writeSpecificationsBasedOnCodePrompt(self, code):
        style = "You write clear and concise technical specifications for code, including descriptions of input parameters, output results, and any assumptions made. You also describe any errors or exceptions that may be raised by the code."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following code:\n```\n" \
                 + "\n\n" + code + "\n```\n\n" \
                 + "Write the specifications based on the code."
        return prompt

    def reviewCodeForErrorsPrompt(self, code):
        style = "You have a keen eye for spotting syntax, logic, and runtime errors in the code. You provide clear and actionable feedback on any issues you find."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Review the following code for errors:\n```\n" \
                 + "\n\n" + code + "\n```\n\n" \
                 + "Provide your feedback on any issues found. Do NOT provide a sample implementation. " \
                 + "Please provide a concise, numbered list of actionable improvements for the code, without including any extraneous text or non-actionable opinions. Keep the audience in mind and maintain a clear and natural tone."
        return prompt

    def reviewCodeForLogicalConsistencyBugsPrompt(self, code):
        style = "You have a talent for spotting logical inconsistencies and potential bugs in the code. You provide clear and actionable feedback on any issues you find, along with suggestions for improvement."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                + "Review the following code for logical consistency and potential bugs:\n\n" \
                + "\n\n" + code + "\n\n\n"\
                + "Provide your feedback on any issues found and suggest improvements. Do NOT provide a sample implementation. Provide only actionable suggestions as a numbered list. " \
                + "Please provide a concise, numbered list of actionable improvements for the code, without including any extraneous text or non-actionable opinions. Keep the audience in mind and maintain a clear and natural tone."
        return prompt

    def reviewCodeForAdherenceToRequirementsPrompt(self, code, requirementsDoc):
        style = "You are skilled in ensuring code adheres to the given requirements. You carefully review the code and provide feedback on its compliance with the requirements, along with any necessary changes."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following code:\n```\n" \
                 + "\n\n" + code + "\n```\n\n" \
                 + "And the following requirements:\n\n" + requirementsDoc + "\n\n" \
                 + "Review the code for adherence to the requirements and provide your feedback. Do NOT provide a sample implementation. " \
                 + "Please provide a concise, numbered list of actionable improvements for the code, without including any extraneous text or non-actionable opinions. Keep the audience in mind and maintain a clear and natural tone."
        return prompt

    def suggestImprovementsPrompt(self, code):
        style = "You have a knack for suggesting improvements to existing code, focusing on efficiency, readability, and maintainability. You provide clear and actionable suggestions for enhancing the code."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following code:\n```\n" \
                 + "\n\n" + code + "\n```\n\n" \
                 + "Suggest improvements to enhance the code's efficiency, readability, and maintainability. Do NOT provide a sample implementation. Provide only actionable suggestions as a numbered list."
        return prompt

    def implementSuggestionsPrompt(self, code, suggestions):
        style = "You are proficient in implementing suggested improvements to existing code. You carefully integrate the suggestions while preserving the original functionality and intent of the code."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following code:\n```\n" \
                 + "\n\n" + code + "\n```\n\n" \
                 + "And the following suggestions for improvement:\n\n" + suggestions + "\n\n" \
                 + "Implement the suggestions in the code while preserving its original functionality and intent."
        return prompt

    def suggestPromptVariantsPrompt(self, selectedPrompt):
        style = "You are creative in generating alternative prompt variants that cover different aspects or approaches to the same topic."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the selected prompt:\n\n" + selectedPrompt + "\n\n" \
                 + "Suggest three different prompt variants that cover different aspects or approaches related to the topic."
        return prompt

    def mergeSuggestionsPrompt(self, suggestionsList):
        style = "You have the ability to carefully analyze, combine, and de-duplicate multiple suggestions, taking into account their similarities and differences. You provide a well-organized, merged list of suggestions without redundancy."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"

        # Construct the suggestions portion of the prompt
        suggestionsText = ""
        for i, suggestions in enumerate(suggestionsList):
            suggestionsText += f"Suggestions Group {i + 1}:\n{suggestions}\n\n"

        prompt = prePrompt \
                 + "Given the following groups of suggestions:\n\n" \
                 + suggestionsText \
                 + "Merge the suggestions into one list, combining similar suggestions and removing duplicates. Ensure the merged list is well-organized and without redundancy."
        return prompt

    def decideBetweenAlternativesPrompt(self, alternativeA, alternativeB):
        style = "You have the ability to carefully evaluate and compare two alternatives, taking into account their advantages and disadvantages. You provide a well-reasoned decision on which alternative is the better choice."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following alternatives:\n\n" \
                 + "Alternative A:\n" + alternativeA + "\n\n" \
                 + "Alternative B:\n" + alternativeB + "\n\n" \
                 + "Decide which alternative is better, taking into account their advantages and disadvantages. Provide a well-reasoned explanation for your decision, and then output the name of the selected alternative on a line all by itself at the end as either \"Alternative A\" or \"Alternative B\" (with quotes). It is very important to output only \"Alternative A\" or \"Alternative B\" in quotes on the last line."
        return prompt

    def writeThreeDifferentProposalsPrompt(self, topic):
        style = "You are skilled in developing multiple proposals for a given topic, each with a unique approach or focus. Your proposals are clear, concise, and well-organized."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following topic:\n\n" + topic + "\n\n" \
                 + "Write three different proposals, each with a unique approach or focus."
        return prompt

    def splitLongCodePrompt(self, code):
        style = cleandoc('''
        You are proficient at organizing large codebases and dividing them into separate files or modules in a clean and logical way. You ensure that the split code maintains its original functionality, and you provide clear instructions on how the code should be organized, including filenames and any necessary imports.
        ''')

        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following long code:\n```\n" \
                 + "\n\n" + code + "\n```\n\n" \
                 + "Split the code into separate files or modules in a clean and logical way while maintaining its original functionality. Provide the following details for each file or module:\n\n" \
                 + "1. Filename (with extension)\n" \
                 + "2. Imports required\n" \
                 + "3. Code snippet\n\n" \
                 + "Present the results in the following format:\n\n" \
                 + "# Module: <modulename>\n" \
                 + "# File: <filename>\n" \
                 + "# ProjectPath: <pathFromProjectRoot>\n" \
                 + "\n\n" \
                 + "<import statements, if any>\n\n" \
                 + "<code snippet>\n" \
                 + "# End of File: <filename>\n\n\n" \
                 + "Include one such block for each file or module, separated by a line of 10 equals signs (==========)."
        return prompt

    def createAbstractInterfaces(self, technicalDesignDoc):
        context = "You are an AI language model trained to generate Python code containing abstract classes and method signatures based on a given technical design document. Your goal is to create abstract interfaces for each class in each module, following the example provided. You should include method signatures with appropriate type hints, docstrings, and assertions or decorators for input validation and return value checks (excluding type checking)."
        prePrompt = context + "\n\n" + self.assignmentPrelude + "\n\n"
        importantStyleNotes = "Separate the overall output document into sections by module. Always use the following on a line by itself as the separator between sections \"#=====HARBULARY_BATTERY=====\". It is very important that this line appears exactly as described here.  Each section should then start with a comment after the separator line which contains the module name, for example:\n\n#=====HARBULARY_BATTERY=====\n# module name goes here on this line\n"
        prompt = prePrompt \
                 + "Technical Design Document:\n\n" \
                 + technicalDesignDoc + "\n\n" \
                 + "Based on the given technical design document, create Python code containing abstract classes representing a contract for each class in each module. Make sure to include the following information in your code:" \
                 + "\n\n1. Method signatures with appropriate type hints." \
                 + "\n2. Docstrings describing the purpose and usage of each method." \
                 + "\n3. Assertions or decorators for input validation and return value checks, but exclude type checking since it's redundant with type hints." \
                 + "\n4. Write out any plausible validations that can be done, as demonstrated in the example." \
                 + "\n5. Include pre-conditions and post-conditions, where applicable." \
                 + "\n\nExample of an annotated method:\n\n" \
                 + "@assert_retval(lambda r: all(e.isupper() for e in r))\n" \
                 + "def example_method(self, arg1: str, arg2: int) -> List[str]:\n" \
                 + "    assert arg1.islower() and 0 < arg2 < 100\n" \
                 + "    \"\"\"This method takes a lowercase string and an integer between 1 and 99, processes them, and returns a list of uppercase strings.\"\"\"\n" \
                 + "    pass\n\n" \
                 + "Remember to focus on creating abstract classes and method signatures without writing any implementation code.\n" \
                 + "Important style notes: " + importantStyleNotes
        return prompt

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
        messages = []
        messages.append({"role":"system", "content": "You are an AI that has been trained to transform input documents into output documents based on given instructions.  You will not retain any memory of anything beyond your own reply, however, your reply may be passed back to you again in the future along with new instructions for producing a different work product from it.  Keep this in mind and be sure to include information in your responses that will be valuable to your future self when it is carrying out new tasks with the information."})
        messages.append({"role": "user", "content": prompt})
        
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

def splitAndCleanSections(document):
    sections = {}
    splitDoc = document.split("#=====HARBULARY_BATTERY=====")
    for i in range(len(splitDoc)-1, -1, -1):
        section = splitDoc[i]
        splitDoc[i] = splitDoc[i].strip()
        if len(splitDoc[i]) == 0:
            del splitDoc[i]
            continue
    assert len(splitDoc) > 1
    for section in splitDoc:
        lines = section.split("\n")
        label = lines[0]
        label = label.replace(r"#","")
        label = label.strip()
        print("label=", label)
        sections[label] = section
    print("len(splitDoc)=", len(splitDoc))
    return sections



class AIAgent():
    def __init__(self):
        pass

def main():
    client = GPTAPIClient('config.yaml')

    # Create an instance of the CodeMaker class
    cm = CodeMaker()

    # Define a requirements document
    requirementsDoc = "Design a simple calculator that can perform addition, subtraction, multiplication, and division."
    requirementsDoc = "Design a fun text adventure game."
    requirementsDoc =\
'''
Workflow Editor

The workflow editor is a user friendly graphical interface used to create & design your workflows. The editor contains a primary Graph area where the workflow will be designed. Surrounding the graph are additional panes such as the Node Palette and Properties Pane used to create your flow. All panes are re-sizable as needed by dragging the dividers if needed.

Toolbar

The Toolbar is located at the top of the workflow editor window and includes the basic functions such as Saving, Printing and view navigation options.

Node Palette

The Node Palette is located on the left side of the workflow editor. The Node Palette contains an organized list of the available Nodes or processors to be used on the graph. To use them just select a node from the palette and drag it onto the appropriate location of the Graph. See Creating & Editing Workflows.

Graph

The central area of the Workflow Editor contains the Graph where the workflow is designed and created. It provides a visual representation of the document workflow showing each node and process through the flow and their connections. As the graph grows it will you can pan & zoom to adjust the view.

Properties Pane

The Properties Pane displays the settings or options available for the currently selected node on the graph.

When no nodes are selected on the graph it will display the Workflow Properties with options such as Name and Startup as well as the Trouble Handling settings for the flow.

Node Metadata Pane

The Node Metadata Pane displays the input and output properties of the currently selected node on the graph. These can be used to debug or diagnose validation issues as well as provide a list of current Variables in the flow.

Visual Display of Nodes and Connections

Nodes should be displayed as a rounded rectangle with circles on the left side representing inputs and circles on the right side representing outputs.  Node connections should be drawn as bezier curves.

UI Interactions with Nodes

Nodes can be moved by clicking and dragging.  Connections can be created between nodes by click-and-drag from an input or output circle,  to an output or input circle on another node.  There should be a right-click context menu that allows for specific operations depending on what was right-clicked, ex "delete connection", "delete node", "add new node" etc.

!! Important: The program is to be implemented in Python using the wxPython library for the UI. This notice should be included in all summaries and child documents !!

'''

    ##########################################################
    # TDD
    prompt = cm.technicalDesignDocumentPrompt(requirementsDoc)
    technicalDesignDocument = client.generateResponse(prompt)

    ##########################################################
    # Abstract Interfaces
    prompt = cm.createAbstractInterfaces(technicalDesignDocument)
    abstractInterfaces = client.generateResponse(prompt)

    # Split the interfaces into separate documents per module
    moduleInterfaces = splitAndCleanSections(abstractInterfaces)
    for mn, mi in moduleInterfaces.items():
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("!! Module interface:!!!!!!!!!!!!!!!!!!!!!!!!")
        print("Module Name:'" + mn + "'")
        print(mi)
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")

    # Write instructions for implementation of each module
    implementerInstructions = {}
    for moduleName, interfaceDefinition in moduleInterfaces.items(): 
        prompt = cm.extractImplementerInstructionsFromTDD(technicalDesignDocument, moduleName, interfaceDefinition)
        ii = client.generateResponse(prompt)
        implementerInstructions[moduleName] = {}
        implementerInstructions[moduleName]["interfaceDefinition"] = interfaceDefinition
        implementerInstructions[moduleName]["implementationInstructions"] = ii

    # Implement each module
    for moduleName, moduleInfo in implementerInstructions.items(): 
        tdd = moduleInfo["interfaceDefinition"] + "\n\n" + moduleInfo["implementationInstructions"]
        #prompt = cm.initialImplementationPrompt(tdd)
        prompt = cm.initialModuleImplementationPrompt(tdd, moduleName)
        code = client.generateResponse(prompt)
        moduleInfo["implementation"] = code

    # we should have interfaceDefinition, implementationsInstructions (with ABC), implementationInstructions, and implementation keys indexed by module name
    moduleHistory = implementerInstructions



    exit(0)
    # Generate the implementation prompt
    prompt = cm.initialImplementationPrompt(technicalDesignDocument)
    # Implement the application using client.generateResponse
    code = client.generateResponse(prompt)


    codeChunks = [code]
    # Perform reviews and improvements in two iterations
    for i in range(2):
        for chunkNum in range(len(codeChunks)-1, -1, -1):
            code = codeChunks[chunkNum]
            print("chunkNum=" + str(chunkNum))
            logger.info("chunkNum=" + str(chunkNum))

            # Summarize the code
            prompt = cm.summarizeCodePrompt(code)
            codeSummary = client.generateResponse(prompt)

            # Review the code for errors
            prompt = cm.reviewCodeForErrorsPrompt(code)
            errorReview = client.generateResponse(prompt)

            # Review the code for logical consistency and potential bugs
            prompt = cm.reviewCodeForLogicalConsistencyBugsPrompt(code)
            consistencyReview = client.generateResponse(prompt)

            # Review the code for adherence to the requirements
            prompt = cm.reviewCodeForAdherenceToRequirementsPrompt(code, requirementsDoc)
            adherenceReview = client.generateResponse(prompt)

            # Get some general suggestions
            prompt = cm.suggestImprovementsPrompt(code)
            improvementSuggestions = client.generateResponse(prompt)

            # Combine review feedback with improvement suggestions
            prompt = cm.mergeSuggestionsPrompt((errorReview, consistencyReview, adherenceReview, improvementSuggestions))
            combinedFeedback = client.generateResponse(prompt)

            # Implement the combined feedback
            prompt = cm.implementSuggestionsPrompt(code, combinedFeedback)
            improvedCode = client.generateResponse(prompt)

            prompt = cm.decideBetweenAlternativesPrompt(code, improvedCode)
            betterCodeDecision = client.generateResponse(prompt)

            # If the improved code is better, update the code
            selection = betterCodeDecision.split("\n")[-1]
            logger.info("DEBUG: selection =" + str(selection))
            print("DEBUG: selection =", selection)
            if "Alternative B" in selection:
                codeChunks[chunkNum] = improvedCode

            # Check the size of the code, if it's getting too big for the context window, refactor it
            codeSize = countTokens(code)
            logger.info("DEBUG: codeSize =" + str(codeSize))
            print("DEBUG: codeSize =", codeSize)
            if codeSize > int(float(MODEL_MAX_TOKENS) / 4.0):
                prompt = cm.splitLongCodePrompt(code)
                refactoredCode = client.generateResponse(prompt)
                codeChunksNew = refactoredCode.split("==========")
                del codeChunks[chunkNum]
                codeChunks.extend(codeChunksNew)
 

    # Output the final code
    print("Final Code:")
    for code in codeChunks:
        print("######################################################")
        print(code)
        print("######################################################")

if __name__ == "__main__":
    main()
