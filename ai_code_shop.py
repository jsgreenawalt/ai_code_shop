#!/usr/bin/python3
import yaml
import os
import git
import openai
from typing import List, Dict

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GITLAB_API_KEY = os.getenv("GITLAB_API_KEY")
GITLAB_PROJECT_ID = os.getenv("GITLAB_PROJECT_ID")

openai.api_key = OPENAI_API_KEY

class Agent:
    def __init__(self, name: str, role: str, tasks: List[Dict]):
        self.name = name
        self.role = role
        self.tasks = tasks

    def execute_task(self, task: Dict, prerequisites: Dict):
        prompt = task["prompt"].format(prerequisites=prerequisites)
        response = openai.Completion.create(engine="text-davinci-002", prompt=prompt, max_tokens=150, n=1, stop=None, temperature=0.5)
        return response.choices[0].text.strip()

    def notify_agent(self, message: str):
        print(f"{self.name}: {message}")

class GitAgent:
    def __init__(self, git_repo_url: str):
        return
        self.git_repo_url = git_repo_url
        self.repo = git.Repo.clone_from(git_repo_url, "temp_repo")

    def commit_and_push(self, file_path: str, message: str):
        return
        self.repo.git.add(file_path)
        self.repo.git.commit("-m", message)
        self.repo.git.push()
    def fetch(self):
        return
        self.repo.git.fetch()

    def pull_file(self, fileName):
        return
        self.repo.git.pull()

def load_agents_from_yaml(file_path: str) -> List[Agent]:
    with open(file_path, "r") as file:
        data = yaml.safe_load(file)
    agents = []
    #for item in data["agents"]:
    for item in data:
        agents.append(Agent("ralph47_" + item["job"], item["job"], item["goals"]))
    return agents

def simulate_code_shop(agents: List[Agent], git_agent: GitAgent, initial_requirements: str):
    requirements_document = initial_requirements

    for agent in agents:
        for task in agent.tasks:
            prerequisites = {}
            if "prerequisites" in task:
                for pre in task["prerequisites"]:
                    prerequisites[pre] = git_agent.pull_file(f"{pre}.md")

            output = agent.execute_task(task, prerequisites)
            output_file_path = f"{task['output_artifact']}.md"
            with open(output_file_path, "w") as file:
                file.write(output)

            git_agent.commit_and_push(output_file_path, f"{agent.name}: {task['output_artifact']} updated")
            agent.notify_agent(f"{task['output_artifact']} updated and pushed to the repo")

        git_agent.pull()

if __name__ == "__main__":
    agents = load_agents_from_yaml("agents.yaml")
    git_agent = GitAgent("https://gitlab.example.com/user/repo.git")
    initial_requirements = "<your_initial_requirements_content_here>"
    simulate_code_shop(agents, git_agent, initial_requirements)

