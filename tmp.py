from pycg import Project
import json

def generate_call_graph(directory):
    # Create a new project
    project = Project()

    # Add all Python files in the given directory to the project
    project.add_directory(directory)

    # Generate the call graph
    project.generate_call_graph()

    # Convert the call graph to JSON and print it
    call_graph_json = json.dumps(project.call_graph.to_json())
    print(call_graph_json)


# Example usage
result = generate_call_graph("./output")
print(result)  # or do whatever you want with the result

