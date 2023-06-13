def main_checkpoint():
    # global client, cm 
    # 
    # # hold all the state as we go
    # programState = {}
    # # Define a requirements document
    # requirementsDoc = "Design a simple calculator that can perform addition, subtraction, multiplication, and division."
    # requirementsDoc = "Design a fun text adventure game."
    # requirementsDoc =\
    # 
    # flow Editor
    # 
    # workflow editor is a user friendly graphical interface used to create & design your workflows. The editor contains a primary Graph area where the workflow will be designed. Surrounding the graph are additional panes such as the Node Palette and Properties Pane used to create your flow. All panes are re-sizable as needed by dragging the dividers if needed.
    # 
    # bar
    # 
    # Toolbar is located at the top of the workflow editor window and includes the basic functions such as Saving, Printing and view navigation options.
    # 
    #  Palette
    # 
    # Node Palette is located on the left side of the workflow editor. The Node Palette contains an organized list of the available Nodes or processors to be used on the graph. To use them just select a node from the palette and drag it onto the appropriate location of the Graph. See Creating & Editing Workflows.
    # 
    # h
    # 
    # central area of the Workflow Editor contains the Graph where the workflow is designed and created. It provides a visual representation of the document workflow showing each node and process through the flow and their connections. As the graph grows it will you can pan & zoom to adjust the view.
    # 
    # erties Pane
    # 
    # Properties Pane displays the settings or options available for the currently selected node on the graph.
    # 
    #  no nodes are selected on the graph it will display the Workflow Properties with options such as Name and Startup as well as the Trouble Handling settings for the flow.
    # 
    #  Metadata Pane
    # 
    # Node Metadata Pane displays the input and output properties of the currently selected node on the graph. These can be used to debug or diagnose validation issues as well as provide a list of current Variables in the flow.
    # 
    # al Display of Nodes and Connections
    # 
    # s should be displayed as a rounded rectangle with circles on the left side representing inputs and circles on the right side representing outputs.  Node connections should be drawn as bezier curves.
    # 
    # nteractions with Nodes
    # 
    # s can be moved by clicking and dragging.  Connections can be created between nodes by click-and-drag from an input or output circle,  to an output or input circle on another node.  There should be a right-click context menu that allows for specific operations depending on what was right-clicked, ex "delete connection", "delete node", "add new node" etc.
    # 
    # mportant: The program is to be implemented in Python using the wxPython library for the UI. This notice should be included in all summaries and child documents !!
    # 
    # 
    # programState = {"requirementsDoc": requirementsDoc}
    # 
    # ##########################################################
    # # TDD
    # prompt = cm.technicalDesignDocumentPrompt(requirementsDoc)
    # technicalDesignDocument = client.generateResponse(prompt)
    # programState["tddPrompt"] = prompt
    # programState["tdd"] = technicalDesignDocument
    # 
    # print("programState before TDD CHECKPOINT:" + str(programState))
    # programState = CHECKPOINT_HERE(programState)
    # print("programState after TDD CHECKPOINT:" + str(programState))
    # 
    # ##########################################################
    # # Abstract Interfaces
    # prompt = cm.createAbstractInterfaces(programState["tdd"])
    # abstractInterfaces = client.generateResponse(prompt)
    # programState["abstractInterfacesPrompt"] = prompt
    # programState["abstractInterfaces"] = cleanCodeResponseSingleBlock(abstractInterfaces)
    # 
    # programState = CHECKPOINT_HERE(programState)
    # 
    # ##########################################################
    # # Split the interfaces into separate documents per module
    # programState["modules"] = {}
    # moduleInterfaces = splitAndCleanSections(programState["abstractInterfaces"])
    # for mn, mi in moduleInterfaces.items():
    #     programState["modules"][mn] = {}
    #     programState["modules"][mn]["interface"] = mi
    #     print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    #     print("!! Module interface:!!!!!!!!!!!!!!!!!!!!!!!!")
    #     print("Module Name:'" + mn + "'")
    #     print(mi)
    #     print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    # 
    # programState = CHECKPOINT_HERE(programState)
    # 
    # #
    # ##########################################################
    # # Split the module interface code into separate sections
    # # we do this the old fashioned way with the AST module.
    # for moduleName, moduleInfo in programState["modules"].items():
    #     newModuleInfo = separateCode(moduleInfo["interface"])
    #     programState["modules"][moduleName].update(newModuleInfo)
    # print("BLARGH")
    # print(json.dumps(programState["modules"], indent=2))
    # 
    # #exit(0)
    # 
    # ##########################################################
    # # Write instructions for implementation of each class and function in a module
    # # gather the prompts and execute them in parallel
    # '''
    #     'importStatements': importStatements,
    #     'globalVars': globalVars,
    #     'globalCode': globalCode,
    #     'classes': classes,
    #     'functions': functions
    # '''
    # prompts = {}
    # for moduleName, moduleInfo in programState["modules"].items(): 
    #     try: x = prompts[moduleName]
    #     except: prompts[moduleName] = {}
    #     for className, classInfo in moduleInfo["classes"].items():
    #         try: x = prompts[moduleName][className]
    #         except: prompts[moduleName][className] = {}
    #         interfaceDefinition = classInfo["code"]
    #         prompt = cm.extractImplementerInstructionsFromTDD(programState["tdd"], className, "class", interfaceDefinition)
    #         prompts[moduleName][className]["prompt"] = prompt
    #         #ii = client.generateResponse(prompt)
    #         #classInfo["implementationInstructions"] = ii
    # # do parallel processing and then extract the results
    # client.submitParallelPromptsDict(prompts)
    # for moduleName, moduleInfo in programState["modules"].items(): 
    #     for className, classInfo in moduleInfo["classes"].items():
    #         classInfo["implementerInstructions"] = prompts[moduleName][className]["response"]
    # programState.update(prompts)
    # 
    # print(json.dumps(programState, indent=2))
    # #
    programState={"__META__":{"ORIGINAL_LINE_NUM":128, "HASH":"2979150d577651d498676bc1491d95e7d726a8baa678fd07620a0901d7211084", "COMMAND": "LOAD"}}
    programState = CHECKPOINT_HERE(programState)
    print(json.dumps(programState, indent=2))
    exit(0)

    ##########################################################
    # Implement each class in each module
    programState["moduleImplementations"] = {}
    for moduleName, moduleInfo in programState["modules"].items(): 
        for abstractClassName, abstractClassInfo in moduleInfo["classes"].items():

            tdd = classInfo["implementerInstructions"] + "\n\n" + classInfo["implementerInstructions"]
        #prompt = cm.initialImplementationPrompt(tdd)
        prompt = cm.initialModuleImplementationPrompt(tdd, moduleName)
        code = client.generateResponse(prompt)
        print("cleaning the above response....")
        code = cleanCodeResponseSingleBlock(code)
        programState["moduleImplementations"][moduleName] = code
        moduleInfo["implementation"] = code

    # we should have interfaceDefinition, implementationsInstructions (with ABC), implementationInstructions, and implementation keys indexed by module name
    programState = CHECKPOINT_HERE(programState)

    ##########################################################
    # Get suggestions from a committee of experts, and then implement those suggetions.
    # Decide if the newly implemented code is better or not -- if it's better, update the code.
    for moduleName, moduleInfo in programState["implementerInstructions"].items(): 
        code = moduleInfo["implementation"]
        prompts = []
        # Review the code for errors
        prompts.append(cm.reviewCodeForErrorsPrompt(code))
        # Review the code for logical consistency and potential bugs
        prompts.append(cm.reviewCodeForLogicalConsistencyBugsPrompt(code))
        # Review the code for adherence to the requirements
        prompts.append(cm.reviewCodeForAdherenceToRequirementsPrompt(code, programState["requirementsDoc"]))
        # Get some general suggestions
        prompts.append(cm.suggestImprovementsPrompt(code))

        # submit the gathered prompts in parallel
        promptResultPairs = client.submitParallelPrompts(prompts)
        suggestionsOnly = []
        for p, r in promptResultPairs:
            suggestionsOnly.append(r)
        prompt = cm.mergeSuggestionsPrompt(suggestionsOnly)
        combinedFeedback = client.generateResponse(prompt)
        moduleInfo["combinedFeedback"] = combinedFeedback

    programState = CHECKPOINT_HERE(programState)

    # blargh
    ##########################################################
    # implement the feedback and check against original implementations
    # to see which is better
    prompts = []
    for moduleName, moduleInfo in programState["implementerInstructions"].items(): 
        code = moduleInfo["implementation"]
        combinedFeedback = moduleInfo["combinedFeedback"]
        prompt = cm.implementSuggestionsPrompt(code, combinedFeedback)
        improvedCode = client.generateResponse(prompt)
        improvedCode = cleanCodeResponseSingleBlock(improvedCode)

        prompt = cm.decideBetweenAlternativesPrompt(code, improvedCode)
        betterCodeDecision = client.generateResponse(prompt)
        selection = betterCodeDecision.split("\n")[-1]
        if "Alternative B" in selection:
            print("!! using improved code")
            moduleInfo["implementation"] = improvedCode
        else:
            print("!! NOT using improved code!")
            print("    DEBUG selection:" + selection)



    programState = CHECKPOINT_HERE(programState)









    exit(0)













    #########################################################
    ### OLD CODE, DEFUNCT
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
