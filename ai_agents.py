#!/usr/bin/python3

import asyncio
import os
import sqlite3
from hashlib import sha256
import hashlib
from pathlib import Path
import openai
import yaml
from copy import deepcopy
import inspect
from time import sleep
from inspect import cleandoc, getsource, getmodule, currentframe
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict
import logging
import traceback
import sys
import re
import textwrap
import ast
import builtins
import time
import tiktoken
import json
import aiohttp
from aiolimiter import AsyncLimiter
from math import fsum
#from jsonpath_ng import parse

# this is 'python-jsonpath' from https://jg-rp.github.io/python-jsonpath/ -- this is the one true jsonpath library
import jsonpath

from fyeah import f

# for gpt-3.5-turbo
MODEL_MAX_TOKENS = 4096
# for gpt-4
MODEL_MAX_TOKENS = 4096

# Get the current script directory
script_dir = os.path.dirname(os.path.abspath(__file__))

# Set up the logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Create a file handler to write logs to a file in the same directory as the script
file_handler = logging.FileHandler(os.path.join(script_dir, 'ai_agents.log'))

class UnixTimeStampFormatter(logging.Formatter):
    def formatTime(self, record, datefmt = None):
        return "{0:.6f}".format(record.created)

file_handler.setFormatter(UnixTimeStampFormatter("%(asctime)s %(levelname)-5.5s [%(name)s] %(message)s"))
logging.getLogger().setLevel(logging.DEBUG)
logging.getLogger().addHandler(file_handler)

############################################################
# UTILITY FUNCTIONS

def extract_between_delimiters(text):
    pattern = r'```(.*?)```'
    matches = re.findall(pattern, text, re.DOTALL)
    #print("text=" + text)
    #print("matches=" + str(matches))
    return matches

# cleans up a response that's intended to contain code
# ex, if there are code blocks in there, get only the stuff
# within the code blocks
def cleanCodeResponseSingleBlock(codeResponse):
    codeResponse = codeResponse.replace('```python', '```')
    codeResponse = codeResponse.replace('```json', '```')
    if '```' in codeResponse:
        return "\n\n".join(extract_between_delimiters(codeResponse))
    else:
        return codeResponse



encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
def countTokens(text, fudge = 1.0) -> int:
    """Returns the number of tokens in a text string."""
    num_tokens = len(encoding.encode(text))
    return int(num_tokens * fudge)


def pluralize(word):
    """
    Pluralizes a given word.

    If the word ends in "s", "x", "z", "sh", or "ch", add "es" to the end.
    If the word ends in "y" preceded by a consonant, replace "y" with "ies".
    Otherwise, just add "s" to the end of the word.

    Args:
        word (str): The word to be pluralized.

    Returns:
        str: The pluralized word.
    """
    if word.endswith(("s", "x", "z", "sh", "ch")):
        return word + "es"
    elif word.endswith("y") and len(word) > 1 and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    else:
        return word + "s"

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
        #print("label=", label)
        section = cleanCodeResponseSingleBlock(section)
        sections[label] = section
    #print("len(splitDoc)=", len(splitDoc))
    return sections

def fixCodeWhitespace(code):
    code = re.sub(r'\n{4,}', '\n\n', code)
    return code

def escapeFString(string):
    return string.replace("{", "{{").replace("}", "}}")

def isAbc(node, className):
    isABCSubclass = any(isinstance(base, ast.Name) and base.id == 'ABC' for base in node.bases)
    startsWithI = className.startswith('I')
    if len(className) > 1 and startsWithI:
        hasCorrectForm = className[1].isupper()
    else:
        hasCorrectForm = False
    print("isAbc returning " + str(hasCorrectForm or isABCSubclass) + " for className " + className)
    return hasCorrectForm or isABCSubclass

def checkCode(codeStr):
    try:
        module = ast.parse(codeStr)
    except:
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("! ERROR: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print(codeStr)
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        assert False


# separate code and make templates for reassembly
def separateCode(codeStr):
    print("codeStr=" + codeStr)
    module = ast.parse(codeStr)

    importStatements = []
    globalVars = []
    globalCode = []
    interfaces = {}
    implementations = {}
    functions = {}

    codeLines = codeStr.split("\n")

    moduleCodeRegenTemplate = escapeFString(codeStr[:])
    #print("moduleCodeRegenTemplate =" + str(moduleCodeRegenTemplate))
    for node in module.body:
        if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
            importStatements.append("\n".join(codeLines[node.lineno - 1:node.end_lineno]))

        elif isinstance(node, ast.ClassDef):
            className = node.name
            #isInterface = className.startswith('I') and any(isinstance(base, ast.Name) and base.id == 'ABC' for base in node.bases)
            isInterface = isAbc(node, className)

            if isInterface:
                targetDict = interfaces
            else:
                targetDict = implementations

            targetDict[className] = {
                'code': "\n".join(codeLines[node.lineno - 1:node.end_lineno]),
                'codeRegenTemplate': escapeFString("\n".join(codeLines[node.lineno - 1:node.end_lineno])),
                'methods': {},
                'attributes': []
            }
            attribNum = 0
            for classNode in node.body:
                if isinstance(classNode, ast.FunctionDef):
                    funcName = classNode.name
                    targetDict[className]['methods'][funcName] = {"code": escapeFString("\n".join(codeLines[classNode.lineno - 1:classNode.end_lineno]))}
                    targetDict[className]['codeRegenTemplate'] = targetDict[className]['codeRegenTemplate'].replace(targetDict[className]['methods'][funcName]["code"], f'{{methods["{funcName}"]["code"]}}')

                elif isinstance(classNode, ast.Assign):
                    targetDict[className]['attributes'].append(escapeFString("\n".join(codeLines[classNode.lineno - 1:classNode.end_lineno])))
                    targetDict[className]['codeRegenTemplate'] = targetDict[className]['codeRegenTemplate'].replace(targetDict[className]['attributes'][-1], f"{{attributes[{attribNum}]}}")
                    attribNum += 1
            #print("codeRegenTemplate =" + str(targetDict[className]['codeRegenTemplate']))

        elif isinstance(node, ast.FunctionDef):
            funcName = node.name
            try: x = functions[funcName]
            except: functions[funcName] = {"code": escapeFString("\n".join(codeLines[node.lineno - 1:node.end_lineno]))}

        elif isinstance(node, ast.Assign):
            globalVars.append(escapeFString("\n".join(codeLines[node.lineno - 1:node.end_lineno])))

        else:
            globalCode.append(escapeFString("\n".join(codeLines[node.lineno - 1:node.end_lineno])))

    importStatements = list(set(importStatements))
    print("importStatements=", importStatements)
    for importStatement in importStatements:
        moduleCodeRegenTemplate = moduleCodeRegenTemplate.replace(importStatement, "")
    statementNum = 0
    for importStatement in importStatements:
        moduleCodeRegenTemplate = f'{{importStatements[{statementNum}]}}\n' + moduleCodeRegenTemplate
        statementNum += 1
    
    statementNum = 0
    for globalVar in globalVars:
        moduleCodeRegenTemplate = moduleCodeRegenTemplate.replace(globalVar, f'{{globalVars[{statementNum}]}}')
        statementNum += 1
    
    blobNum = 0
    for globalCodeBlob in globalCode:
        moduleCodeRegenTemplate = moduleCodeRegenTemplate.replace(globalCodeBlob, f'{{globalCode[{blobNum}]}}')
        blobNum += 1
    
    blobNum = 0
    for interfaceName in interfaces.keys():
        moduleCodeRegenTemplate = moduleCodeRegenTemplate.replace(escapeFString(interfaces[interfaceName]["code"]), f'{{interfaces["{interfaceName}"]["code"]}}')
        blobNum += 1

    blobNum = 0
    for implementationName in implementations.keys():
        moduleCodeRegenTemplate = moduleCodeRegenTemplate.replace(escapeFString(implementations[implementationName]["code"]), f'{{implementations["{implementationName}"]["code"]}}')
        blobNum += 1

    blobNum = 0
    for functionName in functions.keys():
        moduleCodeRegenTemplate = moduleCodeRegenTemplate.replace(functions[functionName]["code"], f'{{functions["{functionName}"]["code"]}}')
        blobNum += 1

    #print("moduleCodeRegenTemplate =" + str(moduleCodeRegenTemplate))
    return {
        'moduleCodeRegenTemplate': fixCodeWhitespace(moduleCodeRegenTemplate),
        'importStatements': importStatements,
        'globalVars': globalVars,
        'globalCode': globalCode,
        'interfaces': interfaces,
        'implementations': implementations,
        'functions': functions
    }


def reassembleAllModuleCode(codeDict):
    # Reassemble interfaces and implementations
    moduleCodeRegenTemplate = codeDict['moduleCodeRegenTemplate']
    importStatements = codeDict['importStatements']
    globalVars = codeDict['globalVars']
    globalCode = codeDict['globalCode']
    interfaces = codeDict['interfaces']
    implementations = codeDict['implementations']
    functions = codeDict['functions']
    for className, classInfo in interfaces.items():
        methods = classInfo['methods']
        attributes = classInfo['attributes']
        classInfo['code'] = fixCodeWhitespace(f(classInfo['codeRegenTemplate']))
    for className, classInfo in implementations.items():
        methods = classInfo['methods']
        attributes = classInfo['attributes']
        classInfo['code'] = fixCodeWhitespace(f(classInfo['codeRegenTemplate']))
    print(moduleCodeRegenTemplate)
    codeDict['code'] = fixCodeWhitespace(f(moduleCodeRegenTemplate))
    #print("moduleCodeRegenTemplate=" + str(moduleCodeRegenTemplate))
    #print("codeDict[code]=" + str(codeDict['code']))



def extract_methods(input_code):
    # Parse input_code to AST
    tree = ast.parse(input_code)

    # Find the class node
    class_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            class_node = node
            break

    if not class_node:
        raise ValueError("No class definition found in input_code")

    # Split input_code into lines
    lines = input_code.splitlines()

    methods = {}
    for node in ast.iter_child_nodes(class_node):
        if isinstance(node, ast.FunctionDef):
            # Get method start and end lines
            method_start_line = node.lineno - 1
            method_end_line = node.end_lineno

            # Add method to the dictionary
            method_lines = lines[method_start_line:method_end_line]
            methods[node.name] = '\n'.join(method_lines)

    return methods

def get_docstring_node(method_node):
    for node in ast.iter_child_nodes(method_node):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Str):
            return node
    return None

def strip_method(input_code, method_name):
    # Parse input_code to AST
    tree = ast.parse(input_code)

    # Find the class and method nodes
    class_node = None
    method_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            class_node = node
        if isinstance(node, ast.FunctionDef) and node.name == method_name:
            method_node = node
            break

    if not class_node:
        raise ValueError("No class definition found in input_code")

    if not method_node:
        raise ValueError(f"No method with name '{method_name}' found in input_code")

    # Split input_code into lines
    lines = input_code.splitlines()

    # Get decorators
    decorator_lines = []
    for decorator in method_node.decorator_list:
        decorator_start_line = decorator.lineno - 1
        decorator_end_line = decorator.end_lineno
        decorator_lines.extend(lines[decorator_start_line:decorator_end_line])

    # Get method definition line
    definition_start_line = method_node.lineno - 1
    definition_end_line = method_node.body[0].lineno - 1
    # The end of the class definition is the line before the first child node
    if method_node.body:
        definition_end_line = method_node.body[0].lineno - 1
    else:
        definition_end_line = method_node.lineno - 1
    definition_lines = lines[definition_start_line:definition_end_line]

    # Get docstring lines
    docstring_lines = []
    docstring = ast.get_docstring(method_node)
    if docstring:
        docstring_node = get_docstring_node(method_node)
        docstring_start_line = docstring_node.lineno - 1
        docstring_end_line = docstring_node.end_lineno
        docstring_lines = lines[docstring_start_line:docstring_end_line]

    # Combine decorators, definition lines, and docstring lines
    #stripped_lines = decorator_lines + definition_lines + docstring_lines
    stripped_lines = definition_lines + docstring_lines
    stripped_lines.append("        # code omitted for brevity")
    stripped_lines.append("        pass")
    return '\n'.join(stripped_lines)


def SpotlightClassSummary(input_code, preserved_methods):
    # Extract methods from input_code
    methods = extract_methods(input_code)

    # Iterate over methods, stripping non-preserved methods
    for method_name, method_code in methods.items():
        if method_name not in preserved_methods:
            stripped_method = strip_method(input_code, method_name)
            input_code = input_code.replace(method_code, stripped_method)

    return input_code

def extractClasses(inputCode):
    # Parse input_code to AST
    tree = ast.parse(inputCode)

    # Split input_code into lines
    lines = inputCode.splitlines()

    classes = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            # Get class start and end lines
            class_start_line = node.lineno - 1
            class_end_line = node.end_lineno

            # Add class to the dictionary
            class_lines = lines[class_start_line:class_end_line]
            classes[node.name] = '\n'.join(class_lines)

    return classes

def stripClass(inputCode, className):
    # Parse input_code to AST
    print("inputCode=", inputCode)
    tree = ast.parse(inputCode)

    # Find the class node
    class_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == className:
            class_node = node
            break

    if not class_node:
        raise ValueError(f"No class with name '{className}' found in inputCode")

    # Split input_code into lines
    lines = inputCode.splitlines()

    # Get class definition start line
    definition_start_line = class_node.lineno
    print("definition_start_line num=", definition_start_line)
    print("definition_start_line=", lines[definition_start_line-1])
    # The end of the class definition is the line before the first child node
    min_lineno = float('inf')
    min_node = None
    for node in ast.iter_child_nodes(class_node):
        print("Examining child node:", node)
        if isinstance(node, ast.FunctionDef) and node.decorator_list:
            print("  node start lineno:", node.decorator_list[0].lineno)
            min_lineno = min(min_lineno, node.decorator_list[0].lineno)
        elif isinstance(node, ast.Name) or isinstance(node, ast.keyword):
            continue
        else:
            print("  node start lineno:", node.lineno)
            min_lineno = min(min_lineno, node.lineno)
    definition_end_line = min_lineno

    # Combine definition lines and comment
    stripped_lines = lines[definition_start_line-1:definition_end_line-1]
    print("definition_start_line=", definition_start_line)
    print("definition_end_line=", definition_end_line)
    print("stripped_lines=", stripped_lines)
    stripped_lines.append("    # code omitted for brevity")
    stripped_lines.append("    pass")

    return '\n'.join(stripped_lines)


def SpotlightModuleSummary(inputCode, className, preservedMethods):
    # Extract classes from input_code
    classes = extractClasses(inputCode)

    # Iterate over classes, spotlighting the specified class and stripping others
    for class_name, class_code in classes.items():
        if class_name == className:
            spotlight_class = SpotlightClassSummary(class_code, preservedMethods)
            inputCode = inputCode.replace(class_code, spotlight_class)
        else:
            stripped_class = stripClass(inputCode, class_name)
            inputCode = inputCode.replace(class_code, stripped_class)

    return inputCode


def getExternalDependenciesOfMethod(moduleCode, className, methodName):
    class DependencyVisitor(ast.NodeVisitor):
        def __init__(self):
            self.edges = []
            self.nodes = {}
            self.current_class = None
            self.current_method = None
            self.current_module = None
            self.import_aliases = {}

        def visit_Import(self, node):
            for alias in node.names:
                if alias.name not in dir(builtins):  # Exclude built-in modules
                    self.nodes[alias.name] = {"id": alias.name, "type": "module"}
                    if alias.asname:
                        self.import_aliases[alias.asname] = alias.name

        def visit_ImportFrom(self, node):
            module = node.module
            for alias in node.names:
                if alias.name not in dir(builtins):  # Exclude built-in modules
                    id = f"{module}.{alias.name}"
                    self.nodes[id] = {"id": id, "type": "module"}
                    if alias.asname:
                        self.import_aliases[alias.asname] = id

        def visit_ClassDef(self, node):
            self.current_class = node.name
            self.generic_visit(node)
            self.current_class = None

        def visit_FunctionDef(self, node):
            self.current_method = node.name
            if isinstance(node.args, ast.arguments):
                for arg in node.args.args:
                    if isinstance(arg.annotation, ast.Name) and arg.annotation.id in self.import_aliases:
                        # Handle type hints
                        id = self.import_aliases[arg.annotation.id]
                        self.edges.append({"from": f"{self.current_module}.{self.current_class}.{self.current_method}", "to": id, "type": "type_hint"})
            self.generic_visit(node)
            self.current_method = None

        def visit_Call(self, node):
            if isinstance(node.func, ast.Name):
                id = f"{self.current_module}.{self.import_aliases.get(node.func.id, node.func.id)}"
                if id not in dir(builtins):  # Exclude built-in functions
                    self.edges.append({"from": f"{self.current_module}.{self.current_class}.{self.current_method}", "to": id, "type": "call"})
            self.generic_visit(node)

        def visit_Attribute(self, node):
            id = f"{self.current_module}.{self.import_aliases.get(node.attr, node.attr)}"
            if id in self.nodes:
                self.edges.append({"from": f"{self.current_module}.{self.current_class}.{self.current_method}", "to": id, "type": "access"})
            self.generic_visit(node)

    tree = ast.parse(moduleCode)
    visitor = DependencyVisitor()
    visitor.current_module = tree.body[0].name if isinstance(tree.body[0], ast.Module) else 'unknown'
    visitor.visit(tree)

    # Cleaning nodes and edges
    node_ids = set([n["id"] for n in visitor.nodes.values()])
    #edges = [e for e in visitor.edges if e["to"] in node_ids and e["from"] in node_ids]
    edges = [e for e in visitor.edges]
    #nodes = [n for n in visitor.nodes.values() if n["id"] in node_ids]
    nodes = [n for n in visitor.nodes.values()] # if n["id"] in node_ids]

    return {"nodes": nodes, "edges": edges}




def getExternalDependenciesOfMethod(moduleName, moduleCode, className, methodName):
    class DependencyVisitor(ast.NodeVisitor):
        def __init__(self, moduleName):
            self.edges = []
            self.nodes = {}
            self.current_class = None
            self.current_method = None
            self.current_module = moduleName
            self.import_aliases = {}

        def visit_Import(self, node):
            for alias in node.names:
                if alias.name not in dir(builtins):  # Exclude built-in modules
                    self.nodes[alias.name] = {"id": alias.name, "type": "module"}
                    if alias.asname:
                        self.import_aliases[alias.asname] = alias.name

        def visit_ImportFrom(self, node):
            module = node.module
            for alias in node.names:
                if alias.name not in dir(builtins):  # Exclude built-in modules
                    id = f"{module}.{alias.name}"
                    self.nodes[id] = {"id": id, "type": "module"}
                    if alias.asname:
                        self.import_aliases[alias.asname] = id

        def visit_ClassDef(self, node):
            self.current_class = node.name
            id = f"{self.current_module}.{node.name}" if self.current_module == moduleName else node.name
            self.nodes[id] = {"id": id, "type": "class"}
            self.generic_visit(node)
            self.current_class = None

        def visit_FunctionDef(self, node):
            self.current_method = node.name
            id = f"{self.current_module}.{self.current_class}.{node.name}" if self.current_module == moduleName else f"{self.current_class}.{node.name}"
            self.nodes[id] = {"id": id, "type": "method"}
            if isinstance(node.args, ast.arguments):
                for arg in node.args.args:
                    if isinstance(arg.annotation, ast.Name) and arg.annotation.id in self.import_aliases:
                        # Handle type hints
                        id = self.import_aliases[arg.annotation.id]
                        self.edges.append({"from": f"{self.current_module}.{self.current_class}.{self.current_method}", "to": id, "type": "type_hint"})
            self.generic_visit(node)
            self.current_method = None

        def get_full_name(self, node):
            names = []
            while isinstance(node, ast.Attribute):
                names.insert(0, node.attr)
                node = node.value
            if isinstance(node, ast.Name):
                names.insert(0, node.id)
            return '.'.join(names)

        def visit_Call(self, node):
            if isinstance(node.func, ast.Attribute):
                full_name = self.get_full_name(node.func)
                module, *rest = full_name.split('.')
                if module in self.import_aliases:
                    module = self.import_aliases[module]
                id = f"{module}{'.' if rest else ''}{'.'.join(rest)}"
                if id not in dir(builtins):  # Exclude built-in functions
                    self.edges.append({"from": f"{self.current_module}.{self.current_class}.{self.current_method}", "to": id, "type": "call"})
            elif isinstance(node.func, ast.Name):
                id = self.import_aliases.get(node.func.id, node.func.id)
                if id not in dir(builtins):  # Exclude built-in functions
                    self.edges.append({"from": f"{self.current_module}.{self.current_class}.{self.current_method}", "to": id, "type": "call"})
            self.generic_visit(node)

        def visit_Attribute(self, node):
            full_name = self.get_full_name(node)
            module, *rest = full_name.split('.')
            if module in self.import_aliases:
                module = self.import_aliases[module]
            id = f"{module}{'.' if rest else ''}{'.'.join(rest)}"
            if id in self.nodes:
                self.edges.append({"from": f"{self.current_module}.{self.current_class}.{self.current_method}", "to": id, "type": "access"})
            self.generic_visit(node)

    tree = ast.parse(moduleCode)
    visitor = DependencyVisitor(moduleName)
    visitor.visit(tree)

    return {"nodes": list(visitor.nodes.values()), "edges": visitor.edges}

    
import ast
from astroid import parse, Attribute, Call, Assign, Import, ImportFrom, ClassDef, FunctionDef

def getExternalDependenciesOfMethod(moduleName, moduleCode, className, methodName):
    class DependencyVisitor(ast.NodeVisitor):
        def __init__(self):
            self.edges = []
            self.nodes = {}
            self.current_class = None
            self.current_method = None
            self.current_module = moduleName
            self.import_aliases = {}

        def visit_ClassDef(self, node):
            self.current_class = node.name
            self.nodes[f"{self.current_module}.{node.name}"] = {"id": f"{self.current_module}.{node.name}", "type": "class"}
            self.generic_visit(node)
            self.current_class = None

        def visit_FunctionDef(self, node):
            self.current_method = node.name
            self.nodes[f"{self.current_module}.{self.current_class}.{node.name}"] = {"id": f"{self.current_module}.{self.current_class}.{node.name}", "type": "method"}
            self.generic_visit(node)
            self.current_method = None

        def visit_Assign(self, node):
            if isinstance(node.targets[0], Attribute) and isinstance(node.targets[0].ctx, ast.Store):
                attribute_name = node.targets[0].attrname
                self.nodes[f"{self.current_module}.{self.current_class}.{attribute_name}"] = {"id": f"{self.current_module}.{self.current_class}.{attribute_name}", "type": "attribute"}

        def visit_Call(self, node):
            if isinstance(node.func, Attribute):
                self.edges.append({
                    "from": f"{self.current_module}.{self.current_class}.{self.current_method}", 
                    "to": f"{self.current_module}.{self.current_class}.{node.func.attrname}", 
                    "type": "call"
                })

        def visit_Attribute(self, node):
            if isinstance(node.ctx, ast.Load):
                self.edges.append({
                    "from": f"{self.current_module}.{self.current_class}.{self.current_method}", 
                    "to": f"{self.current_module}.{self.current_class}.{node.attrname}", 
                    "type": "access"
                })

    tree = parse(moduleCode)
    visitor = DependencyVisitor()
    visitor.visit(tree)
    return {"nodes": list(visitor.nodes.values()), "edges": visitor.edges}

############################################################
RateLimit = None
class GPTAPIClient:
    def __init__(self, configFile):
        global RateLimit
        with open(configFile, 'r') as file:
            self.config = yaml.safe_load(file)

        #openai.api_key = self.config['openai']['api_key']
        self.api_key = self.config['openai']['api_key']
        self.engine = self.config['openai']['engine']
        self.maxTokens = self.config['openai']['max_tokens']
        self.temperature = self.config['openai']['temperature']
        self.maxRequestsPerSecond = (float(self.config['openai']['maxRequestsPerMinute']) * 0.92) / 60.0 #float(self.maxTokens-1) / 60.0
        self.requestInterval = 1.0 / self.maxRequestsPerSecond
        self.maxTokensPerSecond = (float(self.config['openai']['maxTokensPerMinute']) * 0.92) / 60.0
        self.assumedRequestTokens = self.maxTokens
        self.maxRequestsPerSecondAlt = self.maxTokensPerSecond / float(self.assumedRequestTokens)
        print("maxRequestsPerSecond=", self.maxRequestsPerSecond)
        print("maxRequestsPerSecondAlt=", self.maxRequestsPerSecondAlt)
        if self.maxRequestsPerSecondAlt < self.maxRequestsPerSecond:
            self.maxRequestsPerSecond = self.maxRequestsPerSecondAlt
        #self.requestHistory = []
        #self.last_request_time = None
        self.systemMessage = "You are an AI that has been trained to transform input documents into output documents based on given instructions.  You will not retain any memory of anything beyond your own reply, however, your reply may be passed back to you again in the future along with new instructions for producing a different work product from it.  Keep this in mind and be sure to include information in your responses that will be valuable to your future self when it is carrying out new tasks with the information."
        self.grandmasFudgeFactor = 1.077
        if RateLimit == None:
            RateLimit = AsyncLimiter(self.maxRequestsPerSecond * 60.0, 60.0)

    async def apiRequest(self, prompt):
        '''
        # current time as of right now
        current_time = float(time.time())
        # remove history that's scrolled out of our window
        while len(self.requestHistory) > 0 and current_time - self.requestHistory[0] > 1.0:
            self.requestHistory.pop(0)

        if self.last_request_time and len(self.requestHistory) > 0:
            time_since_last_request = (current_time - self.last_request_time)
            if time_since_last_request < self.requestInterval:
                await asyncio.sleep(self.requestInterval - time_since_last_request)
            elif fsum(self.requestHistory) * self.maxTokens >= self.maxTokensPerSecond:
                # sleep until the oldest is due to roll off
                await asyncio.sleep(current_time - self.requestHistory[0])
        else:
            # we're just getting started
            await asyncio.sleep(1.0)
        '''
        promptTokens = countTokens(self.systemMessage + "\n\n" + prompt, self.grandmasFudgeFactor)
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        data = {
            "model": f"{self.engine}",
            "messages": [{"role":"system", "content": self.systemMessage},{"role": "user", "content": prompt}],
            "temperature": self.temperature,
            "max_tokens": self.maxTokens - promptTokens
        }
        #self.last_request_time = int(time.time() * 1000)
        numAttempts = 0
        while True:
            assert numAttempts < 4
            numAttempts += 1
            print("maxRequestsPerSecond=", self.maxRequestsPerSecond)
            async with RateLimit:
                try:
                    #self.last_request_time = float(time.time())
                    #self.requestHistory.append(self.last_request_time)
                    async with aiohttp.ClientSession() as session:
                        try:
                            async with session.post(url, headers=headers, data=json.dumps(data)) as response:
                                result = await response.json()
                                try: result = result["choices"][0]["message"]["content"].strip()
                                except:
                                    print(result)
                                    try: errorType = result["error"]["type"]
                                    except:
                                        print("UNKNOWN ERROR TYPE!")
                                        assert False
                                    if errorType == "server_error":
                                        await asyncio.sleep(1.0)
                                        continue
                                    elif errorType == "tokens" or errorType == "requests":
                                        await asyncio.sleep(1.0)
                                        sleep(1.0)
                                        continue
                                    else:
                                        print("UNKNOWN ERROR TYPE!")
                                        assert False
                                return result
                        except Exception as e:
                            print(e)
                            print("Unknown exception getting http response")
                            try: print(session)
                            except: pass
                            try: print(response)
                            except: pass
                            try: print(result)
                            except: pass
                            exit(0)
                except TimeoutError:
                    await asyncio.sleep(1.0)
                    continue


    async def generateResponse(self, prompt):
        promptTokens = countTokens(self.systemMessage + "\n\n" + prompt, self.grandmasFudgeFactor)
        response = await self.apiRequest(prompt)
        logger.info("=Prompt================================")
        logger.info(prompt)
        logger.info("=======================================")
        logger.info("Prompt tokens:" + str(promptTokens))
        print("=Prompt================================")
        print(prompt)
        print("=======================================")
        print("Prompt tokens:" + str(promptTokens))
        #response = await self.apiRequest(prompt)
        responseTokens = countTokens(response)
        logger.info("=Response==============================")
        logger.info(response)
        logger.info("=======================================")
        logger.info("Response tokens:" + str(responseTokens))
        print("=Response==============================")
        print(response)
        print("=======================================")
        print("Response tokens:" + str(responseTokens))
        return response





class WorkUnit:
    #_class_name = cls.__name__
    #_gptApiClient = GPTAPIClient('config.yaml')
    #_dbName = f"{cls._class_name}_history.db"

    _codeHash = None

    _systemPrompt = cleandoc(
        '''You are an AI that has been trained to transform input documents into output documents based on given instructions.  You will not retain any memory of anything beyond your own reply, however, your reply may be passed back to you again in the future along with new instructions for producing a different work product from it.  Keep this in mind and be sure to include information in your responses that will be valuable to your future self when it is carrying out new tasks with the information.''').strip()

    _identityPrompt = cleandoc(
        '''You are a talented developer who likes to impress with your coding skill, attention to detail, and the completeness of your work.''').strip()

    _defaultStyle = cleandoc(
        '''You always write complete code blocks. You write your explanations in the code comments, and you only output in the form of code '''
        '''blocks -- all of the text that you output should be inside of a single code block, with your thoughts as comments in the code. You Prefer camelCase '''
        '''to underscores whenever possible.''').strip()

    _assignmentPrelude = cleandoc(
        '''Your assignment is as follows:''').strip()

    # override this in child classes with your prompt template
    _promptTemplate = None

    @classmethod
    async def process(cls, **kwargs):
        cls._initClassAttributes()
        cls._initDB()
        return await cls._performTask(**kwargs)

    @classmethod
    def _initClassAttributes(cls):
        cls._class_name = cls.__name__
        try: x = cls._gptApiClient_gpt3
        except: cls._gptApiClient_gpt3 = GPTAPIClient('config.yaml.gpt3')
        try: x = cls._gptApiClient_gpt4
        except: cls._gptApiClient_gpt4 = GPTAPIClient('config.yaml.gpt3')
        cls._dbName = f"{cls._class_name}_history.db"

    @classmethod
    def _initDB(cls):
        with sqlite3.connect(cls._dbName) as conn:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                codeHash TEXT,
                taskDataHash TEXT,
                taskData TEXT,
                resultData TEXT
            )""")

    @classmethod
    def _saveState(cls, codeHash, taskDataHash, taskData, resultData):
        print("Work Unit saving state")
        with sqlite3.connect(cls._dbName) as conn:
            conn.execute("""INSERT INTO state (timestamp, codeHash, taskDataHash, taskData, resultData)
            VALUES (?, ?, ?, ?, ?)""", (time.strftime('%Y-%m-%d %H:%M:%S'), codeHash, taskDataHash, json.dumps(taskData), json.dumps(resultData)))

    @classmethod
    def _loadCachedState(cls, codeHash, taskDataHash):
        #print("Work Unit loading state")
        with sqlite3.connect(cls._dbName) as conn:
            cur = conn.cursor()
            cur.execute("""
            SELECT taskData, resultData
            FROM state
            WHERE codeHash = ? AND taskDataHash = ?
            ORDER BY timestamp DESC
            LIMIT 1""", (codeHash, taskDataHash))
            result = cur.fetchone()

            if result == None:
                print("No matching saved state found")
                return None, None
            return result

    @classmethod
    def _hashClassSource(cls):
        classesToHash = [cls]
        classesToHash.extend(cls.__bases__)


        hasher = hashlib.sha256()
        for c in classesToHash:
            # this sees the change even if the class hasn't been
            # reloaded yet, because it goes and looks on disk
            source = inspect.getsource(c)
            hasher.update(source.encode())

        return hasher.hexdigest()

    @classmethod
    def _hashTaskData(cls, taskData):
        taskDataStr = json.dumps(taskData, sort_keys=True)
        #print("taskDataStr=", taskDataStr)
        return hashlib.sha256(taskDataStr.encode()).hexdigest()

    @classmethod
    async def _isolateInputs(cls, **kwargs):
        pass
    
    @classmethod
    async def _performTask(cls, **kwargs):
        taskData = kwargs
        inputs = await cls._isolateInputs(**kwargs)
        projectData = kwargs["projectData"]
        codeHash = cls._hashClassSource()
        taskDataHash = cls._hashTaskData(inputs)

        savedTaskData, savedResultData = cls._loadCachedState(codeHash, taskDataHash)

        if codeHash != cls._codeHash:
            print("!!!!!!!!! Mismatch between on-disk code and loaded code, returning cached result")
            workResult = savedResultData
            return workResult

        # convert the saved data if we have it
        if savedTaskData is not None:
            savedTaskData = json.loads(savedTaskData)
            savedResultData = json.loads(savedResultData)

        if savedTaskData != inputs or savedResultData is None:
            print("Cached results not found or no longer valid, Running task")
            if savedTaskData != inputs:
                print(" (Saved task data does not match current task data)")
            elif savedResultData is None:
                print(" (No matching saved result data found)")

            # ... Perform the task and save the state ...
            workResult = await cls._doTheThing(**inputs)

            # Save the new state
            cls._saveState(codeHash, taskDataHash, inputs, workResult)

        else:
            #print("No changes to input or code, Using cached result.")
            workResult = savedResultData

        # merge into the projectData
        await cls._mergeResults(inputs, workResult, projectData)

        return workResult

    # by default makes a prompt and gets results from the LLM
    # if you need to do something different or more involved,
    # such as process a list of subdocuments concurrently, then
    # override it.
    @classmethod
    async def _doTheThing(cls, **kwargs):
        workResult = await cls._doTheLLMThing(**kwargs)
        return workResult

    # passed inputs, not projectData
    @classmethod
    async def _doTheLLMThing(cls, **kwargs):
        taskData = kwargs
        try: gpt_version = kwargs["gptVersion"]
        except: gpt_version = "3.5"
        if gpt_version == "3.5":
            gptApiClient = cls._gptApiClient_gpt3
        elif gpt_version == "4":
            gptApiClient = cls._gptApiClient_gpt4
            #gptApiClient = cls._gptApiClient_gpt3
        print("gptVersion=", gpt_version)
        prompt = f(cls._promptTemplate)
        workResult = await gptApiClient.generateResponse(prompt)
        return workResult

    # to be overridden by subclasses
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        pass

    # *IMPORTANT: MUST be implemented by subclasses*!!!
    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        assert False
    



##############################################################################
class TDDMaker(WorkUnit):

    _style = "You write clear, detailed technical design documents with a focus on module and file structure, classes, responsibilities, and abstract interfaces. You include explanations for each part of the system, while avoiding any implementation code."
    _promptTemplate = cleandoc(
        '''
        {cls._identityPrompt}

        {cls._style}

        {cls._assignmentPrelude}

        Given the following requirements:

        ==== BEGIN REQUIREMENTS ====

        {taskData["designDocument"]}
        
        ==== END REQUIREMENTS ====

        Design a system in the form of a detailed technical design document. Include the following information in your document:
        
        Module and file structure
        - Classes with their respective responsibilities
        - Class lifecycle information, including instance ownership, etc
        - Overall interactions and dependencies between components
        - A general description of program control flow

        Remember not to write any implementation code, only stick to the TDD format.
        ''').strip()

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        inputs["designDocument"] = kwargs["designDocument"]
        inputs["gptVersion"] = "4"
        return inputs

    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        tdd = await cls._doTheLLMThing(**kwargs)
        return tdd

    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        projectData["tdd"] = workResult
        projectData["designDocument"] = inputs["designDocument"]

TDDMaker._codeHash = TDDMaker._hashClassSource()

##############################################################################
class ModuleNameGenerator(WorkUnit):
    _context = "You are an AI language model trained to generate appropriate Python filenames for a list of given module names. You extract the list of modules from a given technical design document, and write your output in a well-defined format."
    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        Given the following design document, please extract or infer the module names, and generate appropriate Python filenames for each:

        ==== BEGIN REQUIREMENTS ====

        {taskData["document"]}
        
        ==== END REQUIREMENTS ====

        **Output Syle notes:**
        - File names should be short.
        - File names must not include the word "module".
        - File names must be written in camel case, do not use underscores in file names. For example, write "moduleName.py", do NOT write "module_name.py"
        
        Provide the filenames separated by commas in the same order as the input module names. Do not include any additional text or explanations in your response.

        Example response format: "file1.py, file2.py, file3.py"
        ''').strip()

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        inputs["tdd"] = kwargs["projectData"]["tdd"]
        inputs["gptVersion"] = "3.5"
        return inputs
    
    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        fileNamesStr = await cls._doTheLLMThing(document=kwargs["tdd"])
        fileNamesStr = fileNamesStr.replace('"', "")
        fileNamesStr = fileNamesStr.replace("'", "")
        moduleList = [name.strip().split(".py")[0] for name in fileNamesStr.split(',')]
        return moduleList

    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        try: x = projectData["modules"]
        except: projectData["modules"] = {}
        for moduleName in workResult:
            try: x = projectData["modules"][moduleName]
            except: projectData["modules"][moduleName] = {}

ModuleNameGenerator._codeHash = ModuleNameGenerator._hashClassSource()

##############################################################################
class AbstractInterfacesMaker(WorkUnit):
    _context = "You are an AI language model trained to generate Python code containing abstract classes and method signatures based on a given technical design document. Your goal is to create abstract interfaces for each class in each module, following the example provided. You should include method signatures with appropriate type hints, docstrings, and assertions or decorators for input validation and return value checks (excluding type checking)."
    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        ==== BEGIN TDD ====

        {taskData["tdd"]}
        
        ==== END TDD ====

        ==== BEGIN Modules list ====

        {taskData["moduleList"]}

        ==== END Modules list ====

        Based on the given technical design document and modules list, create Python code containing abstract classes representing a contract for each class in each module. Make sure to include the following information in your code:
          1. Method signatures with appropriate type hints.
          2. Docstrings describing the purpose and usage of each method.
          3. Assertions or decorators for input validation and return value checks, but exclude type checking since it's redundant with type hints.
          4. Write out any plausible validations that can be done, as demonstrated in the example.
          5. Include pre-conditions and post-conditions, where applicable.

        Example of an annotated method:

            @assert_retval(lambda r: all(e.isupper() for e in r))
            def example_method(self, arg1: str, arg2: int) -> List[str]:
                assert arg1.islower() and 0 < arg2 < 100
                """This method takes a lowercase string and an integer between 1 and 99, processes them, and returns a list of uppercase strings."""
                pass
        
        Remember to focus on creating abstract classes and method signatures without writing any implementation code. Interface class names should be prefixed with 'I'

        **IMPORTANT STYLE NOTES:**
        Module names:
        - Use the module names exactly as they appear in the Modules list above -- in the case of a name conflict between the modules list and the TDD, use the name from the modules list.
        Separators:
        - Separate the overall output document into sections by module.
        - Include a comment after the separator line that contains the module name.
        - Always use camel case.
        - *Always* use the following on a line by itself as the separator between sections "#=====HARBULARY_BATTERY=====". Make sure that this line appears exactly as written here, without any deviations. This is very important!

        Separator example:

        #=====HARBULARY_BATTERY=====
        # module name goes here on this line
        ''').strip()

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        inputs["tdd"] = kwargs["projectData"]["tdd"]
        inputs["moduleList"] = list(kwargs["projectData"]["modules"].keys())
        return inputs
    
    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        return await cls._doTheLLMThing(tdd=kwargs["tdd"], moduleList=", ".join(kwargs["moduleList"]))

    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        workResult = splitAndCleanSections(workResult)
        for mn, wr in workResult.items():
            checkCode(wr)
        try: x = projectData["modules"]
        except: projectData["modules"] = {}
        #for moduleName, moduleInterface in zip(inputs["moduleList"], workResult.values()):
        for moduleName in inputs["moduleList"]:
            try: x = projectData["modules"][moduleName]
            except: projectData["modules"][moduleName] = {}
            try: x = projectData["modules"][moduleName]["AbstractInterfaces"]
            except: projectData["modules"][moduleName]["AbstractInterfaces"] = {}
            try: moduleInterface = workResult[moduleName]
            except: moduleInterface = "# No module interfaces found!"
            projectData["modules"][moduleName]["AbstractInterfaces"]["codeString"] = moduleInterface

AbstractInterfacesMaker._codeHash = AbstractInterfacesMaker._hashClassSource()


##############################################################################
class ModuleAbstractInterfacesMaker(WorkUnit):
    _context = "You are an AI language model trained to generate Python code containing abstract classes and method signatures based on a given technical design document. Your goal is to create abstract interfaces for each class in a given module, following the example provided. You should include method signatures with appropriate type hints, docstrings, and assertions or decorators for input validation and return value checks (excluding type checking)."
    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        ==== BEGIN TDD ====

        {taskData["tdd"]}
        
        ==== END TDD ====


        Based on the given technical design document, create Python code containing abstract classes representing a contract for each class in the '{taskData["moduleName"]}' module. Make sure to include the following information in your code:
          1. Method signatures with appropriate type hints.
          2. Docstrings describing the purpose and usage of each method.
          3. Assertions or decorators for input validation and return value checks, but exclude type checking since it's redundant with type hints.
          4. Write out any plausible validations that can be done, as demonstrated in the example.
          5. Include pre-conditions and post-conditions, where applicable.

        Example of an annotated method:

            @assert_retval(lambda r: all(e.isupper() for e in r))
            def example_method(self, arg1: str, arg2: int) -> List[str]:
                assert arg1.islower() and 0 < arg2 < 100
                """This method takes a lowercase string and an integer between 1 and 99, processes them, and returns a list of uppercase strings."""
                pass
        
        Remember to focus on creating abstract classes and method signatures without writing any implementation code. Interface class names should be prefixed with 'I'

        **IMPORTANT STYLE NOTES:**
        - Write your output inside a code block containing only valid python code
        ''').strip()

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        inputs["tdd"] = kwargs["projectData"]["tdd"]
        inputs["moduleList"] = list(kwargs["projectData"]["modules"].keys())
        return inputs
    
    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        tasks = {}
        async with asyncio.TaskGroup() as tg:
            for moduleName in kwargs["moduleList"]:
                tasks[moduleName] = tg.create_task(
                    cls._doTheLLMThing(
                        tdd=kwargs["tdd"],
                        moduleName=moduleName,
                        gptVersion="4"
                    )
                )
        for moduleName, t in tasks.items():
            tasks[moduleName] = cleanCodeResponseSingleBlock(t.result())
        return tasks

    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        for moduleName, moduleInterface in workResult.items():
            checkCode(moduleInterface)
            try: x = projectData["modules"]
            except: projectData["modules"] = {}
            try: x = projectData["modules"][moduleName]
            except: projectData["modules"][moduleName] = {}
            try: x = projectData["modules"][moduleName]["AbstractInterfaces"]
            except: projectData["modules"][moduleName]["AbstractInterfaces"] = {}
            projectData["modules"][moduleName]["AbstractInterfaces"]["codeString"] = moduleInterface

ModuleAbstractInterfacesMaker._codeHash = ModuleAbstractInterfacesMaker._hashClassSource()



##############################################################################
class ModuleTDDMaker(WorkUnit):
    _context = "You write clear, detailed technical design documents for a given module, with a focus on classes, responsibilities, lifecycle, and ownership. You include explanations for each part of the system, while avoiding any implementation code."
    
    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        Given the following technical design document:
        ==== BEGIN TDD ====
        {taskData["tdd"]}
        ==== END TDD ====

        And the following Abstract class interfaces:
        ==== BEGIN Interfaces ====
        {taskData["moduleInterface"]}
        ==== END Interfaces ====

        Based on the given technical design document and class interface definitions, create a more specialized technical desgin document that is targeted towards the implementer of the "{taskData["moduleName"]}" module.  The module-level TDD should contain all of the information needed by the module implementor in order to write the implementation of the module (the original TDD above will not be provided to the implementor). Make sure to include the following information in your module technical design document:
         - Module purpose
         - Interactions with other modules
         - Classes with their respective responsibilities
         - Class lifecycle information, including instance ownership, etc
         - Overall interactions and dependencies between components
         - A general description of program control flow

        **Important Notes:**
        Remember not to write any implementation code, only stick to the TDD format.
        Do not write out any markers or separators, ex ==== BEGIN XXX ==== or ==== END XXX ====, only write out the bare TDD.
        Do not include the abstract interfaces in the TDD, those will be provided separately to the module implementer.
        ''').strip()


    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        inputs["tdd"] = kwargs["projectData"]["tdd"]
        inputs["moduleList"] = list(kwargs["projectData"]["modules"].keys())
        inputs["moduleInterfaces"] = {}
        for moduleName, moduleInfo in kwargs["projectData"]["modules"].items():
            inputs["moduleInterfaces"][moduleName] = moduleInfo["AbstractInterfaces"]["codeString"]
            checkCode(inputs["moduleInterfaces"][moduleName])
        return inputs

    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        tasks = {}
        async with asyncio.TaskGroup() as tg:
            for moduleName, moduleInterface in kwargs["moduleInterfaces"].items():
                tasks[moduleName] = tg.create_task(
                    cls._doTheLLMThing(
                        tdd=kwargs["tdd"],
                        moduleInterface=moduleInterface,
                        moduleName=moduleName,
                        gptVersion="4"
                    )
                )
        for moduleName, t in tasks.items():
            tasks[moduleName] = t.result()
        return tasks


   # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        for moduleName, moduleTdd in workResult.items():
            projectData["modules"][moduleName]["moduleTDD"] = moduleTdd

ModuleTDDMaker._codeHash = ModuleTDDMaker._hashClassSource()


##############################################################################
class ModuleImplementer(WorkUnit):
    _context = "You are an AI language model trained to generate complete and working Python code based on a given technical design document. Your goal is to create concrete classes from the interfaces for each class in the assigned module. You should always include fully implemented methods."
    
    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        Given the following technical design document:
        ==== BEGIN TDD ====
        {taskData["tdd"]}
        ==== END TDD ====

        And the following Abstract class interfaces:
        ==== BEGIN Interfaces ====
        {taskData["moduleInterface"]}
        ==== END Interfaces ====

        Provide a complete and working implementation of the \"{taskData["moduleName"]}\" module in Python. Your task is write out complete and working code, including the concrete subclasses with fully implemented and working methods. You *must* provide a full and working implementation."

        **Important Notes:**
        - Please do not include the abstract interface classes that were already defined
        - Your output should be a code block containing only valid and complete python code
        ''').strip()

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        for moduleName, moduleInfo in kwargs["projectData"]["modules"].items():
            inputs[moduleName] = {}
            inputs[moduleName]["moduleTDD"] = moduleInfo["moduleTDD"]
            inputs[moduleName]["moduleInterface"] = moduleInfo["AbstractInterfaces"]["codeString"]
            inputs[moduleName]["moduleName"] = moduleName
        #inputs["gptVersion"] = "4"
        return inputs

    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        tasks = {}
        async with asyncio.TaskGroup() as tg:
            for moduleName, moduleInfo in kwargs.items():
                tasks[moduleName] = tg.create_task(
                    cls._doTheLLMThing(
                        tdd=moduleInfo["moduleTDD"],
                        moduleInterface=moduleInfo["moduleInterface"],
                        moduleName=moduleName,
                        gptVersion = "4"
                    )
                )
        for moduleName, t in tasks.items():
            tasks[moduleName] = t.result()
        return tasks

    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        for moduleName, moduleImplementation in workResult.items():
            projectData["modules"][moduleName]["moduleImplementation"] = {}
            projectData["modules"][moduleName]["moduleImplementation"]["codeString"] = cleanCodeResponseSingleBlock(moduleImplementation)


ModuleImplementer._codeHash = ModuleImplementer._hashClassSource()



##############################################################################
class ModuleCodeSplitter(WorkUnit):

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        for moduleName, moduleInfo in kwargs["projectData"]["modules"].items():
            inputs[moduleName] = {}
            inputs[moduleName]["moduleImplementation"] = moduleInfo["moduleImplementation"]["codeString"]
            inputs[moduleName]["AbstractInterfaces"] = moduleInfo["AbstractInterfaces"]["codeString"]
            inputs[moduleName]["moduleName"] = moduleName
        return inputs


    # 30
    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        workResult = {}
        for moduleName, moduleInfo in kwargs.items():
            # separate out the code, then reassemble it and store it back for consistency going forward
            combinedCode = moduleInfo["AbstractInterfaces"] + "\n\n\n" + moduleInfo["moduleImplementation"]
            workResult[moduleName] = separateCode(combinedCode)
            reassembleAllModuleCode(workResult[moduleName])
        return workResult

    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        for moduleName, moduleInfo in workResult.items():
            projectData["modules"][moduleName].update(moduleInfo)

ModuleCodeSplitter._codeHash = ModuleCodeSplitter._hashClassSource()


# module json looks like this:
'''
    "propertiesPane.py": {
      "AbstractInterfaces": {
        "codeString": "# code omitted for brevity"
      },
      "moduleTDD": "# code omitted for brevity",
      "moduleImplementation": {
        "codeString": "# code omitted for brevity"
      },
      "importStatements": [
        "from abc import ABC, abstractmethod",
        "from typing import Type"
      ],
      "globalVars": [],
      "globalCode": [],
      "interfaces": {
        "INode": {
          "code": "# code omitted for brevity",
          "methods": {},
          "attributes": []
        },
        "IWorkflowEditor": {
          "code": "# code omitted for brevity",
          "methods": {
            "update_node_properties": "# code omitted for brevity"
          },
          "attributes": []
        }
      },
      "implementations": {
        "PropertiesPane": {
          "code": "# code omitted for brevity",
          "methods": {
            "__init__": "# code omitted for brevity",
            "display_node_properties": "# code omitted for brevity",
            "handle_user_actions": "# code omitted for brevity"
          },
          "attributes": []
        }
      },
      "functions": {}
    },
'''

##############################################################################
class ModuleCodeMethodTargetedSummaryMaker(WorkUnit):
    #_context = "You are a skilled developer who excels at identifying relevant external methods, functions, and variables are called or accessed by a given method or function."
    
    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        Review the following {taskData["codeType"]} code, paying close attention to the {taskData["thingName"]} {taskData["codeType"]}{taskData["suffixStr"]}:
        ==== BEGIN CODE ====
        {taskData["code"]}
        ==== END CODE ====

        Provide a numbered list of methods, functions, modules, globals, variables, and constants within our codebase that are coupled with this {taskData["codeType"]}: {taskData["thingName"]}{taskData["suffixStr"]}, explain your reasoning for each.

        **Important Notes:**
        - At the end of your output, please provide the following formatted json summary inside a code block:
          - Represent Python call graphs and variable access in this JSON format, first create an array of nodes with unique "id" and "type" attributes for each function or variable. Then, create an array of edges by specifying the "from" and "to" nodes using their ids and indicating the relationship type as either "call" for function calls or "access" for variable access. Finally, organize both arrays within a JSON object containing "nodes" and "edges" as keys. The node ids should give a path to the node, for example "moduleName.ClassName.methodName", 'moduleName.FunctionName', 'moduleName.globalName', etc. -- always include the module name if you are able to determine it. For code objects that are in the same class or module, the module name can be found in a comment at the top of the code.
          - exclude nodes that aren't part of any edge from the json
        ''').strip()

    #_context = "You are a developer examining dependencies in a codebase."

    _context = "You are a skilled developer who excels at identifying relevant external methods, functions, and variables are called or accessed by a given method or function."

    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        Please review the following code from the "{taskData["moduleName"]}" module:
        ==== BEGIN CODE ====
        {taskData["code"]}
        ==== END CODE ====

        Analyze the dependencies of the "{taskData["thingName"]}" {taskData["codeType"]}{taskData["suffixStr"]}. Include external calls and variable accesses. Exclude built-ins, literals, basic data types, and internal operations. 

        Provide a list of these dependencies and a JSON summary with nodes and edges, omitting nodes not part of any edge. Use the format:
        - "nodes" (array): Unique "id" (e.g., "moduleName.ClassName.methodName") and "type" attributes for each dependency.  Node types should be one of "function", "method", or "variable"
        - "edges" (array): Specify "from" and "to" nodes using their ids, indicating "call" for function calls or "access" for variable access. Edges must terminate at a method, function, or variable, not at a class.
        IMPORTANT: Filter the following out from your output: built-ins, literals, basic data types, and internal operations. Do not include nodes that are not part of any edge, or edges that depend on nodes that are not present in the nodes array. 
        ''').strip()

    _context = "As a skilled developer, your task is to identify and explain external dependencies in the provided code snippet."

    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        Please review the code from the "{taskData["moduleName"]}" module:
        ==== BEGIN CODE ====
        {taskData["code"]}
        ==== END CODE ====

        Your specific focus is the "{taskData["thingName"]}" {taskData["codeType"]}{taskData["suffixStr"]}. Identify all the methods, functions, and variables this {taskData["codeType"]} depends on, excluding built-ins, literals, basic data types, and internal operations. 

        Subsequently, list these dependencies, giving a clear explanation for each. 

        Finally, construct a JSON summary. This summary should consist of "nodes" and "edges":
            - "nodes" (array): Each dependency should be a unique node, represented by an "id" (e.g., "moduleName.ClassName.methodName") and a "type" (one of "function", "method", or "variable").
            - "edges" (array): Each interaction between the {taskData["codeType"]} and its dependencies is an edge. Specify "from" and "to" nodes using their ids. Use "call" for function calls and "access" for variable accesses.

        Note: Be sure to exclude from the JSON any nodes not part of any edge, as well as any edges that depend on nodes not present in the nodes array. Also, remove any built-ins, literals, basic data types, and internal operations from your output.
        ''').strip()



    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = deepcopy(kwargs["projectData"]["modules"])
        return inputs

    # 10
    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        tasks = {}
        async with asyncio.TaskGroup() as tg:
            # audit implementation methods
            methodCodeIter = jsonpath.finditer('$.*.implementations.*.methods.*.code', kwargs)
            for methodCodeMatch in methodCodeIter:
                moduleName = methodCodeMatch.parts[-6]
                moduleCode = kwargs[moduleName]["code"]
                print("moduleCode=" + moduleCode)
                # make the spotlight summary
                className = methodCodeMatch.parts[-4]
                methodName = methodCodeMatch.parts[-2]
                code = SpotlightModuleSummary(moduleCode, className, ["__init__", methodName])
                # add in the imports
                importStatements = kwargs[moduleName]["importStatements"]
                #code = f"# {moduleName}\n" + "\n".join(importStatements) + "\n\n" + code
                code = f"# {moduleName}" + "\n\n" + code
                print("code=", code)
                #exit(0)
                # ask the llm to get the dep graph
                print("methodName=", methodName)
                externalDependencies = getExternalDependenciesOfMethod(moduleName, code, className, methodName)
                tasks[str(tuple(methodCodeMatch.parts))] = externalDependencies
                logger.info(code)
                logger.info(json.dumps(externalDependencies, indent=1))
                #tasks[str(tuple(methodCodeMatch.parts))] = tg.create_task( cls._doTheLLMThing(
                #    codeType="method", code=code, thingName=methodName, moduleName=moduleName, suffixStr=" of the \"" + className + "\" class") )
            # audit functions
            ji = jsonpath.finditer('$.*.functions.*.code', kwargs)
            for jiMatch in ji:
                tasks[str(tuple(jiMatch.parts))] = tg.create_task(
                    cls._doTheLLMThing( codeType="function", code=jiMatch.obj, thingName=jiMatch.parts[-2], moduleName=moduleName, suffixStr="") )
        #for moduleName, t in tasks.items():
            #tasks[moduleName] = cleanCodeResponseSingleBlock(t.result())
        return tasks

    # 2
    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        for path, obj in workResult.items(): 
            cursor = projectData["modules"]
            path = list(ast.literal_eval(path))
            print("path='" + str(path) + "'")
            path[-1] = "IdentifiedCouplings"
            for p in path[0:len(path)-1]:
                cursor = cursor[p]
            cursor[path[-1]] = obj


ModuleCodeMethodTargetedSummaryMaker._codeHash = ModuleCodeMethodTargetedSummaryMaker._hashClassSource()

##############################################################################


##############################################################################
class ModuleCodeErrorAuditor(WorkUnit):
    _context = "You have a keen eye for spotting syntax, logic, and runtime errors in code. You provide clear and actionable feedback on any issues that you find."
    
    _promptTemplate = textwrap.dedent('''\
        {cls._context}

        {cls._assignmentPrelude}

        Review the following {taskData["codeType"]} for errors:
        ==== BEGIN CODE ====
        {taskData["code"]}
        ==== END CODE ====

        Provide your feedback on any issues found. 

        **Important Notes:**
        - Do NOT provide a sample implementation or corrected code
        - Do NOT include any extraneous text or non-actionable opinions
        - Keep the audience in mind and maintain a clear and natural tone
        - Provide only a concise, numbered list of actionable improvements for the code, one line per action item.
        ''').strip()

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = deepcopy(kwargs["projectData"]["modules"])
        return inputs

    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        tasks = {}
        async with asyncio.TaskGroup() as tg:
            # audit implementation methods
            methodCodeIter = jsonpath.finditer('$.*.implementations.*.methods.*.code', kwargs)
            for methodCodeMatch in methodCodeIter:
                tasks[str(tuple(methodCodeMatch.parts))] = tg.create_task( cls._doTheLLMThing( codeType="method", code=methodCodeMatch.obj))
            # audit functions
            ji = jsonpath.finditer('$.*.functions.*.code', kwargs)
            for jiMatch in ji:
                tasks[str(tuple(jiMatch.parts))] = tg.create_task( cls._doTheLLMThing( codeType="function", code=jiMatch.obj))
        for moduleName, t in tasks.items():
            tasks[moduleName] = t.result()
        return tasks

    # 1
    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        for path, obj in workResult.items(): 
            cursor = projectData["modules"]
            path = list(ast.literal_eval(path))
            print("path='" + str(path) + "'")
            path[-1] = "ActionItemsErrorAudit"
            for p in path[0:len(path)-1]:
                cursor = cursor[p]
            cursor[path[-1]] = obj


ModuleCodeErrorAuditor._codeHash = ModuleCodeErrorAuditor._hashClassSource()



##############################################################################
# last one
class ModuleSerializer(WorkUnit):

    # Return a dict of only the things we're using from the input.
    # If you include anything that gets modified other than what's needed (like projectData stuffs),
    # the input hashing won't work correctly!
    @classmethod
    async def _isolateInputs(cls, **kwargs):
        inputs = {}
        for moduleName, moduleInfo in kwargs["projectData"]["modules"].items():
            inputs[moduleName] = {}
            inputs[moduleName]["moduleImplementation"] = moduleInfo["moduleImplementation"]["codeString"]
            inputs[moduleName]["moduleName"] = moduleName
        return inputs

    # passed inputs, not projectData
    @classmethod
    async def _doTheThing(cls, **kwargs):
        fileNames = list(kwargs.keys())
        return "Created or refreshed disk files in output dir"

    # workResult is whatever got returned by _doTheThing
    @classmethod
    async def _mergeResults(cls, inputs, workResult, projectData):
        outputFolder = "output"
        os.makedirs(outputFolder, exist_ok=True)
        for moduleName, moduleInfo in inputs.items():
            filePath = os.path.join(outputFolder, moduleName)
            with open(filePath, 'w') as f:
                f.write(moduleInfo["moduleImplementation"])

ModuleSerializer._codeHash = ModuleSerializer._hashClassSource()
