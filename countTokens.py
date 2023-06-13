#!/usr/bin/python3
import tiktoken
import sys
import select
import time

encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")

def countTokens(text: str) -> int:
    """Returns the number of tokens in a text string."""
    num_tokens = len(encoding.encode(text))
    return num_tokens

def read_stdin(timeout: float) -> str:
    input_buffer = []
    while sys.stdin in select.select([sys.stdin], [], [], timeout)[0]:
        input_buffer.append(sys.stdin.read(1))
    return ''.join(input_buffer)

def file_mode(input_file: str):
    with open(input_file, "r") as file:
        text = file.read()

    token_count = countTokens(text)
    print(f"Token count: {token_count}")

def paste_mode():
    print("Paste your input and wait for 0.5 seconds to see the token count.")

    while True:
        state = 'waiting'
        input_buffer = []

        while state != 'done':
            input_text = read_stdin(0.5)
            if input_text:
                input_buffer.append(input_text)
                state = 'pasting'
            elif state == 'pasting':
                state = 'done'
            else:
                time.sleep(0.5)

        token_count = countTokens(''.join(input_buffer))
        print("#############")
        print(f"Token count: {token_count}")
        print("#############")
        print("Paste more input or press Ctrl+C to exit.")

def main():
    if len(sys.argv) == 2:
        input_file = sys.argv[1]
        file_mode(input_file)
    else:
        paste_mode()

if __name__ == "__main__":
    main()

