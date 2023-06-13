#!/usr/bin/python3
import asyncio
#from ai_agent import AsyncAgent, global_mail_system
import ai_agents
from pathlib import Path
from hashlib import sha256
from importlib import reload, import_module
from inspect import cleandoc, getsource, getmodule, currentframe
import sys, json


class ClassWatcher:
    def __init__(self):
        print("Initializing ClassWatcher")
        self.agent_module_name = "ai_agents"
        self.source_file = Path(self.agent_module_name + ".py")
        self.source_file_hash = self.hash_source_file()

    def hash_source_file(self):
        with open(self.source_file, "rb") as f:
            return sha256(f.read()).hexdigest()

    async def checkFileSource(self):
        global ai_agents
        new_hash = self.hash_source_file()
        if new_hash != self.source_file_hash:
            self.source_file_hash = new_hash
            try:
                '''
                for agent in self.agents.values():
                    await agent["instance"].stop()
                '''
                print(sys.modules[self.agent_module_name])
                # reload twice? LOL
                reload(sys.modules[self.agent_module_name])
                ai_agents = import_module(self.agent_module_name)
                reload(sys.modules[self.agent_module_name])
                ai_agents = import_module(self.agent_module_name)
            except Exception as e:
                print(f"Error reloading code: {e}")
            else:
                print("Code reloaded successfully")


async def main():

    # check class file for changes and reload it as-needed.
    cw = ClassWatcher()
    print("Starting main loop")

    # main loop, chains go here.
    while True:
        await asyncio.sleep(1.0)
        await cw.checkFileSource()

        designDocument = cleandoc('''\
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

''').strip()
        designDocument = cleandoc('''\
Create a fun text adventure game in Python using the curses library.  Give it depth and breadth.  Use your imagination and intelligence to design the game world, game mechanics, and the architecture of the program.

**Title: Enchanted Odyssey**

**Features, Requirements, and Aspirations:**

1. **World Design:** The game will take place in a diverse world filled with various landscapes - mountains, forests, seas, caves, towns, and more. There will be unique areas to explore, each with their own specific features and creatures.

2. **Character Customization:** The player will be able to choose different character types (e.g., warrior, mage, rogue), each with unique abilities and playstyles.

3. **Quest System:** The game will have a main storyline, but also various side quests that the player can choose to engage in. Quests can be obtained from NPCs (Non-Playable Characters), ancient scrolls, or mysterious artifacts.

4. **Combat System:** There will be a turn-based combat system with a variety of spells, weapons, and abilities. Players will engage in combat with various types of creatures and enemies.

5. **Inventory and Equipment System:** The player can acquire a wide range of items and equipment. Each item or piece of equipment can affect the character's attributes or skills.

6. **Puzzle Solving:** There will be puzzles to solve, some of which may require certain items, spells, or a specific level of an ability to complete.

7. **Dialogue System:** The game will have a branching dialogue system that allows players to interact with NPCs. Dialogue choices can affect story outcomes, alliances, and reputations.

8. **Day/Night and Weather System:** The world will have a day/night cycle and a dynamic weather system that can affect gameplay.

9. **Permadeath:** Optional permadeath feature for increased challenge.

10. **Save and Load System:** Players should be able to save their progress and load it later.

**Architecture:**

This game will follow the Model-View-Controller (MVC) pattern:

1. **Model:** This will contain the game's state, including the player's character, inventory, current location, and quests status.

2. **View:** This will be responsible for displaying the game's state to the player, including their location, character stats, dialogue, and combat outcomes.

3. **Controller:** This will handle input from the player, update the Model accordingly, and then notify the View to update its display.

In terms of coding, it may be helpful to break down the game into several Python classes or modules, such as:

- `Game`: Handles the overall game state and loop.
- `Player`: Defines the player's character, including their attributes, skills, inventory, and current status.
- `Location`: Represents a location in the world, including its features, items, and NPCs.
- `Item`: Represents an item that can be used or equipped.
- `Enemy`: Defines an enemy's attributes and abilities.
- `Quest`: Represents a quest with its goals and rewards.

**Potential Expansions:**

- **Multiplayer Mode:** Players can join forces to complete quests or battle against each other.
- **Crafting System:** Collect materials and create your own items or equipment.
- **Pet System:** Players can adopt, train, and battle with pets.
- **Reputation System:** Player's actions affect their standing with different factions, opening or closing certain quest lines and rewards.
- **Customizable Player Housing:** Players can purchase and customize their own in-game residence.
- **Extended Endgame Content:** After completing the main storyline, players have access to advanced dungeons and bosses.
''').strip()

        ##################################################################
        # Start chains
        #

        projectData = {}

        # make Technical Design Document from Design Document, and do the initial population of the projectData structure
        await ai_agents.TDDMaker.process(designDocument=designDocument, projectData=projectData)
        # projectData now has designDocument and tdd

        # TODO - feedback loop for improving TDD
        #exit(0)

        # Get canonical module names
        await ai_agents.ModuleNameGenerator.process(projectData=projectData)

        # make Abstract Interfaces from Technical Design Document
        await ai_agents.ModuleAbstractInterfacesMaker.process(projectData=projectData)

        # make a new TDD targeted at each module implementor from the original TDD
        # and the abstract interfaces for each module.
        await ai_agents.ModuleTDDMaker.process(projectData=projectData)

        # implement each module using what we just built above
        await ai_agents.ModuleImplementer.process(projectData=projectData)

        # split the code up into sections by type down to class/function level
        await ai_agents.ModuleCodeSplitter.process(projectData=projectData)

        # make targeted summaries of code related to or coupled with each method/function
        async with asyncio.TaskGroup() as tg:
            tg.create_task(ai_agents.ModuleCodeMethodTargetedSummaryMaker.process(projectData=projectData))

        # make some improvement passes
        #async with asyncio.TaskGroup() as tg:
        #    tg.create_task(ai_agents.ModuleCodeErrorAuditor.process(projectData=projectData))


        # write out the code to disk
        await ai_agents.ModuleSerializer.process(projectData=projectData)

        await asyncio.sleep(1)
        print("projectData=\n", json.dumps(projectData, indent=2))


        #
        # End chains
        ##################################################################

if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        print("EXITED.")

