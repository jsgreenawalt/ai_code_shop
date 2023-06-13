# This is a simple calculator program that performs basic arithmetic operations.

from typing import Tuple, Union

def add(num1: float, num2: float) -> float:
    """Return the sum of num1 and num2."""
    return num1 + num2

def subtract(num1: float, num2: float) -> float:
    """Return the difference between num1 and num2."""
    return num1 - num2

def multiply(num1: float, num2: float) -> float:
    """Return the product of num1 and num2."""
    return num1 * num2

def divide(num1: float, num2: float) -> float:
    """
    Return the quotient of num1 and num2.
    Raise an error for division by zero or invalid input.
    """
    if num2 == 0:
        raise ValueError("Cannot divide by zero. Please enter a non-zero value for the second number.")
    else:
        return num1 / num2

def handle_number_input(prompt: str) -> float:
    """
    Prompt the user for valid input for the number.
    Return the number as a float.
    """
    while True:
        try:
            num = float(input(prompt))
            break
        except ValueError:
            print("Error: Please enter a valid number.")
    return num

def handle_operation_input() -> str:
    """
    Prompt the user for valid input for the operation.
    Return the operation as a string.
    """
    while True:
        operation = input("Enter the operation (+, -, *, /): ")
        if operation not in ['+', '-', '*', '/']:
            print("Error: Invalid operation. Please enter a valid operation (+, -, *, /).")
        else:
            break
    return operation

def calculate(num1: float, num2: float, operation: str) -> float:
    """
    Map the operation input to the corresponding function using a dictionary.
    Return the result of the operation or raise an error for invalid input.
    """
    operations = {'+': add, '-': subtract, '*': multiply, '/': divide}
    try:
        result = operations[operation](num1, num2)
    except KeyError:
        raise ValueError("Invalid operation input. Please enter a valid operation (+, -, *, /).")
    except ZeroDivisionError:
        raise ValueError("Cannot divide by zero. Please enter a non-zero value for the second number.")
    except OverflowError:
        raise ValueError("The result is too large to display.")
    else:
        return result

def main() -> None:
    """
    Wrap the user input and operation logic to make the code more modular and reusable.
    """
    num1 = handle_number_input("Enter the first number: ")
    num2 = handle_number_input("Enter the second number: ")
    operation = handle_operation_input()
    try:
        result = calculate(num1, num2, operation)
        print(f"The result of {num1} {operation} {num2} is {result:.2f}")
    except ValueError as e:
        print("Error: ", e)

if __name__ == '__main__':
    main()
