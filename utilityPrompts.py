from inspect import cleandoc

class UtilityPrompts:
    def __init__(self):
        # identity prompt
        self.identityPrompt = cleandoc('''
        You are a talented individual who likes to impress with your attention to detail, critical thinking, and the completeness of your work.
        ''')

        # style
        self.defaultStyle = cleandoc('''
        You always provide complete and well-organized responses. You write your explanations clearly and concisely, ensuring they are easy to understand.
        ''')

        # assignment prelude
        self.assignmentPrelude = cleandoc('''
        Your assignment is as follows:
        ''')

    def suggestImprovementsPrompt(self, situation):
        style = "You have a knack for suggesting improvements to existing situations or processes, focusing on efficiency, clarity, and effectiveness. You provide clear and actionable suggestions for enhancement."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following situation:\n\n" \
                 + situation + "\n\n" \
                 + "Suggest improvements to enhance its efficiency, clarity, and effectiveness. Provide only actionable suggestions as a numbered list."
        return prompt

    def implementSuggestionsPrompt(self, situation, suggestions):
        style = "You are proficient in implementing suggested improvements to existing situations or processes. You carefully integrate the suggestions while preserving the original purpose and intent."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following situation:\n\n" \
                 + situation + "\n\n" \
                 + "And the following suggestions for improvement:\n\n" + suggestions + "\n\n" \
                 + "Implement the suggestions while preserving the original purpose and intent."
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

    def brainstormSolutionsPrompt(self, problem):
        style = "You are skilled in brainstorming multiple creative solutions to a given problem. Your solutions are diverse, innovative, and practical."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following problem:\n\n" + problem + "\n\n" \
                 + "Brainstorm at least five diverse and creative solutions to the problem."
        return prompt

    def prioritizeTasksPrompt(self, tasks):
        style = "You have a talent for prioritizing tasks based on their importance, urgency, and impact. You provide a well-organized list of tasks in order of priority."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following tasks:\n\n" + tasks + "\n\n" \
                 + "Prioritize the tasks based on their importance, urgency, and impact. Provide a well-organized list of tasks in order of priority."
        return prompt

    def evaluateRisksPrompt(self, situation):
        style = "You are proficient in identifying and evaluating potential risks in a given situation. You provide a clear and concise analysis of the risks and their potential impact."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following situation:\n\n" + situation + "\n\n" \
                 + "Identify and evaluate the potential risks in the situation. Provide a clear and concise analysis of the risks and their potential impact."
        return prompt

    def createPlanOfActionPrompt(self, goal):
        style = "You are adept at creating well-structured and detailed plans of action to achieve a specific goal. Your plans consider potential obstacles, resources, and timelines."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following goal:\n\n" + goal + "\n\n" \
                 + "Create a well-structured and detailed plan of action to achieve the goal, considering potential obstacles, resources, and timelines."
        return prompt

    def analyzeStrengthsAndWeaknessesPrompt(self, entity):
        style = "You have the ability to objectively analyze the strengths and weaknesses of an entity, such as a person, team, or organization. You provide a balanced and comprehensive assessment."
        prePrompt = self.identityPrompt + "\n\n" + style + "\n\n" + self.assignmentPrelude + "\n\n"
        prompt = prePrompt \
                 + "Given the following entity:\n\n" + entity + "\n\n" \
                 + "Analyze the strengths and weaknesses of the entity, providing a balanced and comprehensive assessment."
        return prompt

    def generatePromptPrompt(self, identityPrompt, style, originalTask, outputFormat):
        prePrompt = identityPrompt + "\n\n" + style + "\n\n" + originalTask + "\n\n"
        prompt = prePrompt \
                 + "Generate a prompt that will require the user to provide an output in the following format: " \
                 + outputFormat + ".\n\n" \
                 + "Your prompt should be clear and concise, and should provide all necessary information for the user to complete the task successfully. " \
                 + "Be sure to include any required input parameters or constraints. " \
                 + "Remember to provide an example of the expected output format.\n\n" \
                 + "Once you have generated your prompt, copy and paste it into the output field below."
        return prompt

