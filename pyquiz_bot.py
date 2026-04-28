"""
Py_Q_Bot - Python Quiz Telegram Bot
A Telegram bot that conducts Python programming quizzes at different difficulty levels.
"""

import logging
import sqlite3
import random
import string
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
)

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_NAME = "quiz_bot.db"

# Myanmar dataset for responses
MYANMAR_DATASET = None

def load_myanmar_dataset():
    """Load Myanmar dataset from HuggingFace."""
    global MYANMAR_DATASET
    try:
        from datasets import load_dataset
        MYANMAR_DATASET = load_dataset('amkyawdev/myanmar-llm-data', split='train')
        logger.info(f"Myanmar dataset loaded: {len(MYANMAR_DATASET)} samples")
    except Exception as e:
        logger.error(f"Failed to load dataset: {e}")
        MYANMAR_DATASET = None


def get_myanmar_response(tag=None):
    """Get a random Myanmar response from dataset."""
    if MYANMAR_DATASET is None:
        return None
    
    try:
        if tag:
            filtered = [d for d in MYANMAR_DATASET if tag in d.get('tags', [])]
        else:
            filtered = list(MYANMAR_DATASET)
        
        if filtered:
            sample = random.choice(filtered)
            messages = sample.get('messages', [])
            # Get last user message
            for msg in reversed(messages):
                if msg.get('role') == 'assistant' or msg.get('role') == 'user':
                    return msg.get('content', '')
    except Exception as e:
        logger.error(f"Error getting response: {e}")
    
    return None

# Quiz questions database - 100 questions per level (10 rounds x 10 questions)
QUIZ_QUESTIONS = {
    "Easy": [
        # Round 1-10 (100 questions total)
        {
            "question": "What is the correct way to create a variable in Python?",
            "option_a": "var x = 5",
            "option_b": "x = 5",
            "option_c": "int x = 5",
            "option_d": "x := 5",
            "correct_answer": "B",
        },
        {
            "question": "Which of these is NOT a Python data type?",
            "option_a": "int",
            "option_b": "str",
            "option_c": "char",
            "option_d": "float",
            "correct_answer": "C",
        },
        {
            "question": "How do you print 'Hello' in Python 3?",
            "option_a": "print 'Hello'",
            "option_b": "echo 'Hello'",
            "option_c": "print('Hello')",
            "option_d": "printf('Hello')",
            "correct_answer": "C",
        },
        {
            "question": "What does the // operator do in Python?",
            "option_a": "Exponentiation",
            "option_b": "Division",
            "option_c": "Floor Division",
            "option_d": "Modulus",
            "correct_answer": "C",
        },
        {
            "question": "Which keyword is used to define a function in Python?",
            "option_a": "function",
            "option_b": "def",
            "option_c": "func",
            "option_d": "define",
            "correct_answer": "B",
        },
        {
            "question": "What is the output of: print(2 + 3 * 2)",
            "option_a": "10",
            "option_b": "8",
            "option_c": "12",
            "option_d": "6",
            "correct_answer": "B",
        },
        {
            "question": "Which function is used to get user input in Python?",
            "option_a": "input()",
            "option_b": "get()",
            "option_c": "read()",
            "option_d": "scan()",
            "correct_answer": "A",
        },
        {
            "question": "What is the data type of: 3.14",
            "option_a": "int",
            "option_b": "str",
            "option_c": "float",
            "option_d": "bool",
            "correct_answer": "C",
        },
        {
            "question": "How do you write a comment in Python?",
            "option_a": "// comment",
            "option_b": "/* comment */",
            "option_c": "# comment",
            "option_d": "-- comment",
            "correct_answer": "C",
        },
        {
            "question": "What is the result of: 10 // 3",
            "option_a": "3.33",
            "option_b": "3",
            "option_c": "1",
            "option_d": "4",
            "correct_answer": "B",
        },
        # More questions 11-20
        {"question": "What is the output of: type(5)?", "option_a": "<class 'int'>", "option_b": "<class 'float'>", "option_c": "<class 'str'>", "option_d": "<class 'number'>", "correct_answer": "A"},
        {"question": "Which is a valid variable name?", "option_a": "2name", "option_b": "my_name", "option_c": "class", "option_d": "for", "correct_answer": "B"},
        {"question": "What is len('Python')?", "option_a": "5", "option_b": "6", "option_c": "7", "option_d": "8", "correct_answer": "B"},
        {"question": "What is 2**3?", "option_a": "6", "option_b": "8", "option_c": "9", "option_d": "5", "correct_answer": "B"},
        {"question": "Which is a boolean value?", "option_a": "True", "option_b": "true", "option_c": "TRUE", "option_d": "yes", "correct_answer": "A"},
        {"question": "What is 'Hello' + 'World'?", "option_a": "HelloWorld", "option_b": "Hello World", "option_c": "Hello+World", "option_d": "Helloworld", "correct_answer": "A"},
        {"question": "What is 10 % 3?", "option_a": "1", "option_b": "3", "option_c": "0", "option_d": "33", "correct_answer": "A"},
        {"question": "Which is a string?", "option_a": "123", "option_b": "'123'", "option_c": "123", "option_d": "a123", "correct_answer": "B"},
        {"question": "What is int(3.7)?", "option_a": "3", "option_b": "4", "option_c": "3.7", "option_d": "37", "correct_answer": "A"},
        {"question": "What is str(123)?", "option_a": "123", "option_b": "'123'", "option_c": "one two three", "option_d": "error", "correct_answer": "B"},
        # Questions 21-30
        {"question": "What is the output of: bool(0)?", "option_a": "True", "option_b": "False", "option_c": "0", "option_d": "1", "correct_answer": "B"},
        {"question": "What is bool(1)?", "option_a": "True", "option_b": "False", "option_c": "0", "option_d": "1", "correct_answer": "A"},
        {"question": "What is 'p' * 3?", "option_a": "ppp", "option_b": "p p p", "option_c": "3p", "option_d": "p3", "correct_answer": "A"},
        {"question": "What is [1,2] + [3,4]?", "option_a": "[1,2,3,4]", "option_b": "[1,2][3,4]", "option_c": "[1,2,3,4]", "option_d": "error", "correct_answer": "A"},
        {"question": "What is 5 > 3?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "3", "correct_answer": "A"},
        {"question": "What is 'a' in 'cat'?", "option_a": "True", "option_b": "False", "option_c": "0", "option_d": "1", "correct_answer": "A"},
        {"question": "What is round(3.7)?", "option_a": "3", "option_b": "4", "option_c": "3.7", "option_d": "37", "correct_answer": "B"},
        {"question": "What is abs(-5)?", "option_a": "5", "option_b": "-5", "option_c": "0", "option_d": "-1", "correct_answer": "A"},
        {"question": "What is min([3,1,2])?", "option_a": "1", "option_b": "2", "option_c": "3", "option_d": "6", "correct_answer": "A"},
        {"question": "What is max([3,1,2])?", "option_a": "1", "option_b": "2", "option_c": "3", "option_d": "6", "correct_answer": "C"},
        # Questions 31-40
        {"question": "What is sum([1,2,3])?", "option_a": "1", "option_b": "6", "option_c": "123", "option_d": "3", "correct_answer": "B"},
        {"question": "What is sorted([3,1,2])?", "option_a": "[1,2,3]", "option_b": "[3,2,1]", "option_c": "[1,2,3]", "option_d": "[2,1,3]", "correct_answer": "A"},
        {"question": "What is reversed([1,2,3])?", "option_a": "[3,2,1]", "option_b": "[1,2,3]", "option_c": "object", "option_d": "error", "correct_answer": "C"},
        {"question": "What is 'hello'.upper()?", "option_a": "hello", "option_b": "Hello", "option_c": "HELLO", "option_d": "hello", "correct_answer": "C"},
        {"question": "What is 'HELLO'.lower()?", "option_a": "HELLO", "option_b": "hello", "option_c": "Hello", "option_d": "HELLO", "correct_answer": "B"},
        {"question": "What is 'hello'.replace('h','H')?", "option_a": "Hello", "option_b": "hello", "option_c": "HELLo", "option_d": "hello", "correct_answer": "A"},
        {"question": "What is 'a b'.split()?", "option_a": "['a b']", "option_b": "['a','b']", "option_c": "['a', 'b']", "option_d": "error", "correct_answer": "C"},
        {"question": "What is '-'.join(['a','b'])?", "option_a": "ab", "option_b": "a-b", "option_c": "-ab-", "option_d": "a b", "correct_answer": "B"},
        {"question": "What is len([])?", "option_a": "0", "option_b": "1", "option_c": "-1", "option_d": "None", "correct_answer": "A"},
        {"question": "What is [0]*3?", "option_a": "[0,0,0]", "option_b": "[3]", "option_c": "[0,0,0,0]", "option_d": "[0]", "correct_answer": "A"},
        # Questions 41-50
        {"question": "What is bool('')?", "option_a": "True", "option_b": "False", "option_c": "0", "option_d": "error", "correct_answer": "B"},
        {"question": "What is 'py'[0]?", "option_a": "p", "option_b": "y", "option_c": "py", "option_d": "error", "correct_answer": "A"},
        {"question": "What is 'py'[-1]?", "option_a": "p", "option_b": "y", "option_c": "py", "option_d": "error", "correct_answer": "B"},
        {"question": "What is 'python'[0:2]?", "option_a": "py", "option_b": "python", "option_c": "yt", "option_d": "py:", "correct_answer": "A"},
        {"question": "What is 'python'[2:]?", "option_a": "python", "option_b": "thon", "option_c": "py", "option_d": "thon", "correct_answer": "D"},
        {"question": "What is 'py' in 'python'?", "option_a": "True", "option_b": "False", "option_c": "0", "option_d": "1", "correct_answer": "A"},
        {"question": "What is 'x' not in 'python'?", "option_a": "True", "option_b": "False", "option_c": "0", "option_d": "1", "correct_answer": "A"},
        {"question": "What is None == None?", "option_a": "True", "option_b": "False", "option_c": "None", "option_d": "error", "correct_answer": "A"},
        {"question": "What is type(None)?", "option_a": "<class 'NoneType'>", "option_b": "<class 'None'>", "option_c": "<class 'void'>", "option_d": "error", "correct_answer": "A"},
        {"question": "What is 5==5 and 3>1?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "3", "correct_answer": "A"},
        # Questions 51-60
        {"question": "What is 5==5 or 3<1?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "3", "correct_answer": "A"},
        {"question": "What is not False?", "option_a": "True", "option_b": "False", "option_c": "0", "option_d": "1", "correct_answer": "A"},
        {"question": "What is 5 is 5?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "1", "correct_answer": "A"},
        {"question": "What is 'hello' is 'hello'?", "option_a": "True", "option_b": "False", "option_c": "error", "option_d": "1", "correct_answer": "A"},
        {"question": "What is 5 != 3?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "3", "correct_answer": "A"},
        {"question": "What is 5 >= 5?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "error", "correct_answer": "A"},
        {"question": "What is 5 <= 5?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "error", "correct_answer": "A"},
        {"question": "What is (1,2) + (3,)?", "option_a": "(1,2,3)", "option_b": "(1,2)(3)", "option_c": "(1,2,3)", "option_d": "error", "correct_answer": "A"},
        {"question": "What is {(1,2)}?", "option_a": "{1,2}", "option_b": "{(1,2)}", "option_c": "set", "option_d": "error", "correct_answer": "B"},
        {"question": "What is tuple([1,2])?", "option_a": "[1,2]", "option_b": "(1,2)", "option_c": "(1,2)", "option_d": "1,2", "correct_answer": "C"},
        # Questions 61-70
        {"question": "What is list((1,2))?", "option_a": "[1,2]", "option_b": "(1,2)", "option_c": "[1,2]", "option_d": "1,2", "correct_answer": "C"},
        {"question": "What is dict([(1,2)])?", "option_a": "{}", "option_b": "{1: 2}", "option_c": "[1,2]", "option_d": "error", "correct_answer": "B"},
        {"question": "What is float(5)?", "option_a": "5.0", "option_b": "5", "option_c": "5.0", "option_d": "0.5", "correct_answer": "A"},
        {"question": "What is str(5.0)?", "option_a": "5", "option_b": "5.0", "option_c": "'5.0'", "option_d": "5.0", "correct_answer": "C"},
        {"question": "What is int('5')?", "option_a": "5", "option_b": "'5'", "option_c": "5", "option_d": "error", "correct_answer": "A"},
        {"question": "What is chr(65)?", "option_a": "65", "option_b": "A", "option_c": "a", "option_d": "error", "correct_answer": "B"},
        {"question": "What is ord('A')?", "option_a": "65", "option_b": "A", "option_c": "97", "option_d": "error", "correct_answer": "A"},
        {"question": "What is hex(255)?", "option_a": "0xff", "option_b": "255", "option_c": "'ff'", "option_d": "ff", "correct_answer": "A"},
        {"question": "What is bin(5)?", "option_a": "0b101", "option_b": "101", "option_c": "'101'", "option_d": "5", "correct_answer": "A"},
        {"question": "What is oct(8)?", "option_a": "0o10", "option_b": "8", "option_c": "'10'", "option_d": "10", "correct_answer": "A"},
        # Questions 71-80
        {"question": "What is pow(2,3)?", "option_a": "6", "option_b": "8", "option_c": "9", "option_d": "5", "correct_answer": "B"},
        {"question": "What is divmod(10,3)?", "option_a": "3", "option_b": "(3,1)", "option_c": "[3,1]", "option_d": "3,1", "correct_answer": "B"},
        {"question": "What is hash('a')?", "option_a": "a", "option_b": "number", "option_c": "0", "option_d": "error", "correct_answer": "B"},
        {"question": "What is id(5)?", "option_a": "5", "option_b": "address", "option_c": "number", "option_d": "error", "correct_answer": "C"},
        {"question": "What is isinstance(5,int)?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "int", "correct_answer": "A"},
        {"question": "What is issubclass(int,object)?", "option_a": "True", "option_b": "False", "option_c": "int", "option_d": "object", "correct_answer": "A"},
        {"question": "What is hasattr(5,'real')?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "real", "correct_answer": "A"},
        {"question": "What is getattr(5,'real')?", "option_a": "True", "option_b": "False", "option_c": "5", "option_d": "5", "correct_answer": "D"},
        {"question": "What is setattr(5,'x',1)?", "option_a": "error", "option_b": "object", "option_c": "None", "option_d": "True", "correct_answer": "A"},
        {"question": "What is delattr(5,'x')?", "option_a": "error", "option_b": "object", "option_c": "None", "option_d": "True", "correct_answer": "A"},
        # Questions 81-90
        {"question": "What is vars(5)?", "option_a": "{}", "option_b": "error", "option_c": "None", "option_d": "5", "correct_answer": "A"},
        {"question": "What is zip([1,2],[3,4])?", "option_a": "[1,2,3,4]", "option_b": "[(1,3),(2,4)]", "option_c": "[(1, 3), (2, 4)]", "option_d": "error", "correct_answer": "C"},
        {"question": "What is map(int,['1','2'])?", "option_a": "[1,2]", "option_b": "object", "option_c": "error", "option_d": "None", "correct_answer": "B"},
        {"question": "What is filter(bool,[0,1,2])?", "option_a": "[1,2]", "option_b": "[1,2]", "option_c": "[1, 2]", "option_d": "[1,2]", "correct_answer": "D"},
        {"question": "What is range(3)?", "option_a": "[0,1,2]", "option_b": "range(0,3)", "option_c": "(0,1,2)", "option_d": "0,1,2", "correct_answer": "B"},
        {"question": "What is enumerate(['a','b'])?", "option_a": "[(0,'a'),(1,'b')]", "option_b": "object", "option_c": "error", "option_d": "None", "correct_answer": "B"},
        {"question": "What is any([False,True,False])?", "option_a": "True", "option_b": "False", "option_c": "False", "option_d": "True", "correct_answer": "A"},
        {"question": "What is all([True,True,False])?", "option_a": "True", "option_b": "False", "option_c": "error", "option_d": "0", "correct_answer": "B"},
        {"question": "What is ord('a')?", "option_a": "97", "option_b": "65", "option_c": "a", "option_d": "1", "correct_answer": "A"},
        {"question": "What is chr(97)?", "option_a": "A", "option_b": "a", "option_c": "97", "option_d": "65", "correct_answer": "B"},
        # Questions 91-100
        {"question": "What is input('name:')?", "option_a": "user input", "option_b": "name: user input", "option_c": "prompt", "option_d": "error", "correct_answer": "A"},
        {"question": "What is open('file.txt','r')?", "option_a": "file object", "option_b": "content", "option_c": "error", "option_d": "None", "correct_answer": "A"},
        {"question": "What is open('file.txt','w')?", "option_a": "file object", "option_b": "content", "option_c": "error", "option_d": "None", "correct_answer": "A"},
        {"question": "What is 'Hello {}' .format('World')?", "option_a": "Hello World", "option_b": "Hello {} World", "option_c": "Hello", "option_d": "World", "correct_answer": "A"},
        {"question": "What is f'5+5={5+5}'?", "option_a": "5+5=10", "option_b": "10", "option_c": "5+5=5+5", "option_d": "error", "correct_answer": "A"},
        {"question": "What is r'\\n'?", "option_a": "new line", "option_b": "\\n", "option_c": "newline", "option_d": "error", "correct_answer": "B"},
        {"question": "What is b'hello'?", "option_a": "hello", "option_b": "bytes", "option_c": "error", "option_d": "b'hello'", "correct_answer": "B"},
        {"question": "What is memoryview(b'hello')?", "option_a": "bytes", "option_b": "memory", "option_c": "object", "option_d": "error", "correct_answer": "C"},
        {"question": "What is bytearray(5)?", "option_a": "5 bytes", "option_b": "empty", "option_c": "object", "option_d": "error", "correct_answer": "A"},
        {"question": "What is slice(5)?", "option_a": "0:5", "option_b": "object", "option_c": "5", "option_d": "error", "correct_answer": "B"},
    ],
    "Middle": [
        {
            "question": "What is the output of: [i for i in range(5)]?",
            "option_a": "[0, 1, 2, 3, 4, 5]",
            "option_b": "[0, 1, 2, 3, 4]",
            "option_c": "[1, 2, 3, 4, 5]",
            "option_d": "[1, 2, 3, 4]",
            "correct_answer": "B",
        },
        {
            "question": "How do you access the value for key 'name' in a dictionary?",
            "option_a": "dictionary['name']",
            "option_b": "dictionary.name",
            "option_c": "dictionary.get('name')",
            "option_d": "Both A and C",
            "correct_answer": "D",
        },
        {
            "question": "What does *args allow in a function?",
            "option_a": "Named arguments",
            "option_b": "Variable number of arguments",
            "option_c": "No arguments",
            "option_d": "Default arguments",
            "correct_answer": "B",
        },
        {
            "question": "Which method adds an element to the end of a list?",
            "option_a": "list.add()",
            "option_b": "list.append()",
            "option_c": "list.insert()",
            "option_d": "list.push()",
            "correct_answer": "B",
        },
        {
            "question": "What is a correct for loop syntax to iterate a list?",
            "option_a": "for i in list",
            "option_b": "for i in list:",
            "option_c": "Both A and B",
            "option_d": "for i from list",
            "correct_answer": "C",
        },
        {
            "question": "How do you add an element to a dictionary?",
            "option_a": "dict.add(key, value)",
            "option_b": "dict[key] = value",
            "option_c": "dict.push(key, value)",
            "option_d": "dict.append(key, value)",
            "correct_answer": "B",
        },
        {
            "question": "What does len([1, 2, 3, 4]) return?",
            "option_a": "3",
            "option_b": "4",
            "option_c": "5",
            "option_d": "2",
            "correct_answer": "B",
        },
        {
            "question": "What is the correct way to reverse a list?",
            "option_a": "list.reverse()",
            "option_b": "list[::-1]",
            "option_c": "Both A and B",
            "option_d": "reversed(list)",
            "correct_answer": "C",
        },
        {
            "question": "How do you check if a key exists in a dictionary?",
            "option_a": "key in dict",
            "option_b": "dict.contains(key)",
            "option_c": "dict.has_key(key)",
            "option_d": "dict.exists(key)",
            "correct_answer": "A",
        },
        {
            "question": "What does range(1, 5) produce?",
            "option_a": "[1, 2, 3, 4, 5]",
            "option_b": "[1, 2, 3, 4]",
            "option_c": "[0, 1, 2, 3, 4]",
            "option_d": "[1, 2, 3]",
            "correct_answer": "B",
        },
    ],
    "Next": [
        {
            "question": "What is a decorator in Python?",
            "option_a": "A design pattern",
            "option_b": "A function that modifies another function",
            "option_c": "A class method",
            "option_d": "A comment",
            "correct_answer": "B",
        },
        {
            "question": "What does the yield keyword do?",
            "option_a": "Returns a value",
            "option_b": "Pauses a generator",
            "option_c": "Creates a coroutine",
            "option_d": "Exits a function",
            "correct_answer": "B",
        },
        {
            "question": "How do you handle exceptions in Python?",
            "option_a": "try-catch",
            "option_b": "try-except",
            "option_c": "catch-except",
            "option_d": "handle-error",
            "correct_answer": "B",
        },
        {
            "question": "What is the correct way to create a class in Python?",
            "option_a": "class MyClass:",
            "option_b": "class MyClass()",
            "option_c": "class MyClass {}",
            "option_d": "Both A and B",
            "correct_answer": "D",
        },
        {
            "question": "What is __init__ in a Python class?",
            "option_a": "A magic method",
            "option_b": "A constructor",
            "option_c": "A destructor",
            "option_d": "A private method",
            "correct_answer": "B",
        },
        {
            "question": "What is inheritance in Python?",
            "option_a": "A way to hide data",
            "option_b": "A class can derive from another class",
            "option_c": "A type of loop",
            "option_d": "A function definition",
            "correct_answer": "B",
        },
        {
            "question": "What does @staticmethod do?",
            "option_a": "Creates a static variable",
            "option_b": "Makes a method that doesn't need self",
            "option_c": "Creates a private method",
            "option_d": "Makes a read-only method",
            "correct_answer": "B",
        },
        {
            "question": "What is a generator in Python?",
            "option_a": "A type of list",
            "option_b": "A function that yields values",
            "option_c": "A class method",
            "option_d": "A loop construct",
            "correct_answer": "B",
        },
        {
            "question": "What does finally do in exception handling?",
            "option_a": "Runs always, even if error occurs",
            "option_b": "Catches all errors",
            "option_c": "Ends the program",
            "option_d": "Logs the error",
            "correct_answer": "A",
        },
        {
            "question": "What is self in a Python class?",
            "option_a": "A reference to the class itself",
            "option_b": "A reference to the instance",
            "option_c": "A constructor",
            "option_d": "A destructor",
            "correct_answer": "B",
        },
    ],
}


def init_database():
    """Initialize SQLite database with tables."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            name TEXT NOT NULL,
            unique_id TEXT UNIQUE NOT NULL,
            current_level TEXT DEFAULT 'Easy',
            easy_score INTEGER DEFAULT 0,
            middle_score INTEGER DEFAULT 0,
            next_score INTEGER DEFAULT 0,
            registered_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create quiz_questions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            level TEXT NOT NULL,
            question TEXT NOT NULL,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct_answer TEXT
        )
    """)

    # Insert quiz questions if not already present
    for level, questions in QUIZ_QUESTIONS.items():
        for q in questions:
            cursor.execute(
                """INSERT OR IGNORE INTO quiz_questions 
                   (level, question, option_a, option_b, option_c, option_d, correct_answer)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    level,
                    q["question"],
                    q["option_a"],
                    q["option_b"],
                    q["option_c"],
                    q["option_d"],
                    q["correct_answer"],
                ),
            )

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")


def generate_unique_id():
    """Generate a unique ID in format Q@XXXX where X is alphanumeric."""
    while True:
        chars = string.ascii_uppercase + string.digits
        random_str = "".join(random.choices(chars, k=4))
        unique_id = f"Q@{random_str}"

        # Check if ID already exists
        conn = sqlite3.connect(DATABASE_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT unique_id FROM users WHERE unique_id = ?", (unique_id,))
        result = cursor.fetchone()
        conn.close()

        if not result:
            return unique_id


def get_user_by_telegram_id(telegram_id):
    """Get user from database by Telegram ID."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
    )
    user = cursor.fetchone()
    conn.close()
    return user


def register_user(telegram_id, name):
    """Register a new user in the database."""
    unique_id = generate_unique_id()
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO users (telegram_id, name, unique_id) VALUES (?, ?, ?)""",
        (telegram_id, name, unique_id),
    )
    conn.commit()
    conn.close()
    return unique_id


def update_user_level(telegram_id, level):
    """Update user's current level."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET current_level = ? WHERE telegram_id = ?", (level, telegram_id)
    )
    conn.commit()
    conn.close()


def update_user_score(telegram_id, level, score):
    """Update user's score for a specific level."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    score_column = f"{level.lower()}_score"
    cursor.execute(
        f"UPDATE users SET {score_column} = ? WHERE telegram_id = ?", (score, telegram_id)
    )
    conn.commit()
    conn.close()


def get_all_users_scores():
    """Get all users' scores sorted by highest score."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        """SELECT name, unique_id, current_level, 
           easy_score + middle_score + next_score as total_score,
           registered_date FROM users ORDER BY total_score DESC"""
    )
    users = cursor.fetchall()
    conn.close()
    return users


def get_quiz_questions(level):
    """Get quiz questions for a specific level from database."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM quiz_questions WHERE level = ?", (level,)
    )
    all_questions = cursor.fetchall()
    conn.close()
    
    # Randomly select 10 questions from the pool
    if len(all_questions) >= 10:
        questions = random.sample(all_questions, 10)
    else:
        questions = all_questions
    
    return questions


# Conversation states
(
    WAITING_FOR_NAME,
    WAITING_FOR_LEVEL_SELECTION,
    WAITING_FOR_ANSWER,
) = range(3)

# Quiz state storage in memory
user_quiz_state = {}


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    user = update.message.from_user
    telegram_id = user.id

    # Check if user is already registered
    existing_user = get_user_by_telegram_id(telegram_id)

    if existing_user:
        # User already exists, show welcome back message
        await update.message.reply_text(
            f"Welcome back, {existing_user[2]}! \n\nYour ID: {existing_user[3]}\n\n"
            f"Type /ChooseLevel to select a level and start a new quiz,\n"
            f"or /Scores to see the rankings!"
        )
        return ConversationHandler.END

    # New user - ask for name (Burmese greeting)
    await update.message.reply_text(
        "Hi, မင်္ဂလာပါ! Hello, let's start practicing.\n\nPlease tell me your name."
    )
    return WAITING_FOR_NAME


async def receive_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive user's name and register them."""
    user = update.message.from_user
    telegram_id = user.id
    user_text = update.message.text.strip()

    # Check if user sends a greeting
    greetings = ["hi", "hello", "မင်္ဂလာပါ", "hi မင်္ဂလာပါ", "hello!", "hi!"]
    if user_text.lower() in [g.lower() for g in greetings]:
        await update.message.reply_text(
            "Hello, let's start practicing.\n\nPlease tell me your name."
        )
        return WAITING_FOR_NAME
    
    if not user_text or len(user_text) < 2:
        await update.message.reply_text("Please enter a valid name.")
        return WAITING_FOR_NAME

    # Register user
    name = user_text
    unique_id = register_user(telegram_id, name)

    # Create level selection keyboard
    keyboard = [
        [InlineKeyboardButton("Easy", callback_data="level_Easy")],
        [InlineKeyboardButton("Middle", callback_data="level_Middle")],
        [InlineKeyboardButton("Next", callback_data="level_Next")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Your ID is: {unique_id}\n\n"
        "Please choose your level:",
        reply_markup=reply_markup,
    )
    return WAITING_FOR_LEVEL_SELECTION


async def level_selection_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle level selection."""
    query = update.callback_query
    await query.answer()

    user = query.from_user
    telegram_id = user.id

    # Extract level from callback data
    level = query.data.replace("level_", "")
    update_user_level(telegram_id, level)

    # Initialize quiz state
    questions = get_quiz_questions(level)
    user_quiz_state[telegram_id] = {
        "questions": questions,
        "current_index": 0,
        "score": 0,
        "level": level,
    }

    # Ask first question
    await query.message.reply_text(
        f"You chose: {level} level\n\nQuestion 1/10:"
    )
    await ask_question(query.message.chat_id, context.bot, telegram_id)

    return WAITING_FOR_ANSWER


async def ask_question(chat_id, bot, telegram_id):
    """Ask the current quiz question."""
    state = user_quiz_state.get(telegram_id)
    if not state:
        return

    questions = state["questions"]
    current_index = state["current_index"]

    if current_index >= len(questions):
        # Quiz completed
        await complete_quiz(chat_id, bot, telegram_id)
        return

    q = questions[current_index]
    question_text = f"{q[2]}\n\n"
    question_text += f"A) {q[3]}\n"
    question_text += f"B) {q[4]}\n"
    question_text += f"C) {q[5]}\n"
    question_text += f"D) {q[6]}"

    # Create keyboard with navigation and answers
    keyboard = []
    
    # Navigation buttons
    keyboard.append([InlineKeyboardButton("🔄 Reselect Level", callback_data="reselect_level")])
    
    # Answer buttons
    keyboard.append([
        InlineKeyboardButton("A", callback_data=f"answer_A_{current_index}"),
        InlineKeyboardButton("B", callback_data=f"answer_B_{current_index}"),
        InlineKeyboardButton("C", callback_data=f"answer_C_{current_index}"),
        InlineKeyboardButton("D", callback_data=f"answer_D_{current_index}"),
    ])
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Show question number
    progress = f"Question {current_index + 1}/10\n\n"
    await bot.send_message(chat_id, text=progress + question_text, reply_markup=reply_markup)


async def answer_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle answer selection."""
    query = update.callback_query
    await query.answer()

    user = query.from_user
    telegram_id = user.id
    
    logger.info(f"Answer callback from {telegram_id}: {query.data}")

    # Parse callback data - format: answer_X_Y
    data = query.data
    
    if not data.startswith("answer_"):
        return
    
    # Extract answer and index properly
    parts = data.replace("answer_", "").split("_")
    answer = parts[0]
    current_index = int(parts[1])
    
    logger.info(f"User {telegram_id} answered {answer} for question {current_index}")

    # Get user state
    state = user_quiz_state.get(telegram_id)
    if not state:
        logger.warning(f"No quiz state for user {telegram_id}")
        await query.message.reply_text("No active quiz. Use /ChooseLevel to start!")
        return

    questions = state["questions"]
    logger.info(f"User {telegram_id} has {len(questions)} questions, current: {state['current_index']}")
    
    if current_index >= len(questions):
        await query.message.reply_text("Question not found. Please continue!")
        return
    
    q = questions[current_index]
    correct_answer = q[7]

    is_correct = answer.upper() == correct_answer.upper()

    # True/False feedback
    if is_correct:
        feedback = "✅ True - Your answer is correct!"
    else:
        feedback = "❌ False - Your answer is wrong!"

    # Update score
    if is_correct:
        state["score"] += 1
    
    # Move to next question
    next_index = current_index + 1
    state["current_index"] = next_index
    user_quiz_state[telegram_id] = state
    
    logger.info(f"Score updated: {state['score']}, next question: {next_index}")

    # Check if quiz completed
    if next_index >= len(questions):
        await complete_quiz(query.message.chat_id, context.bot, telegram_id)
        return

    # Show next question with navigation buttons
    keyboard = []
    
    # Back button (if not first question)
    if current_index > 0:
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data=f"back_{current_index}")])
    
    # Next button
    keyboard.append([InlineKeyboardButton("➡️ Next", callback_data=f"next_{next_index}")])
    
    # Reselect level button
    keyboard.append([InlineKeyboardButton("🔄 Reselect Level", callback_data="reselect_level")])
    
    # Answer buttons for next question
    keyboard.append([
        InlineKeyboardButton("A", callback_data=f"answer_A_{next_index}"),
        InlineKeyboardButton("B", callback_data=f"answer_B_{next_index}"),
        InlineKeyboardButton("C", callback_data=f"answer_C_{next_index}"),
        InlineKeyboardButton("D", callback_data=f"answer_D_{next_index}"),
    ])
    
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Get next question
    q_next = questions[next_index]
    question_text = f"{feedback}\n\n"
    question_text += f"Question {next_index + 1}/10\n\n{q_next[2]}\n\n"
    question_text += f"A) {q_next[3]}\n"
    question_text += f"B) {q_next[4]}\n"
    question_text += f"C) {q_next[5]}\n"
    question_text += f"D) {q_next[6]}"

    await query.message.reply_text(question_text, reply_markup=reply_markup)


async def complete_quiz(chat_id, bot, telegram_id):
    """Handle quiz completion."""
    state = user_quiz_state.get(telegram_id)
    if not state:
        return

    level = state["level"]
    score = state["score"]

    # Save score to database
    update_user_score(telegram_id, level, score)

    # Clear quiz state
    del user_quiz_state[telegram_id]

    # Show completion message with keyboard options
    emoji = "🎉"
    message = f"{emoji} You completed {level} level!\n\n"
    message += f"Your score: {score}/10\n\n"
    message += "Choose what you want to do:"

    keyboard = [
        [InlineKeyboardButton("🔄 Change Level", callback_data="level_change")],
        [InlineKeyboardButton("📊 View Scores", callback_data="view_scores")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await bot.send_message(chat_id, text=message, reply_markup=reply_markup)


async def handle_level_change(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle level change button."""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    telegram_id = user.id
    
    # Show level selection
    keyboard = [
        [InlineKeyboardButton("Easy", callback_data="level_Easy")],
        [InlineKeyboardButton("Middle", callback_data="level_Middle")],
        [InlineKeyboardButton("Next", callback_data="level_Next")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.reply_text(
        "Choose your level:", reply_markup=reply_markup
    )


async def handle_view_scores(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle view scores button."""
    query = update.callback_query
    await query.answer()
    
    # Show scoreboard
    users = get_all_users_scores()
    
    if not users:
        await query.message.reply_text("No scores yet!")
        return

    message = "🏆 *Scoreboard*\n\n"
    message += "━━━━━━━━━━━━━━━━━━━━━\n"
    
    for i, user_data in enumerate(users, 1):
        name, unique_id, level, total_score, date = user_data
        name_display = name[:12] + "..." if len(name) > 12 else name
        message += f"{i}. {name_display} - {total_score} pts\n"

    message += "━━━━━━━━━━━━━━━━━━━━━"
    
    await query.message.reply_text(message, parse_mode="Markdown")


async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle answer for True/False format."""
    # This is a fallback handler - the main logic is in answer_callback
    pass


async def handle_back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle back button to go to previous question."""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    telegram_id = user.id
    
    state = user_quiz_state.get(telegram_id)
    if not state:
        await query.message.reply_text("No active quiz. Use /ChooseLevel to start!")
        return
    
    # Get the previous question index
    data = query.data
    prev_index = int(data.replace("back_", ""))
    
    questions = state["questions"]
    
    if prev_index >= len(questions):
        await query.message.reply_text("Question not found!")
        return
    
    q = questions[prev_index]
    
    question_text = f"Question {prev_index + 1}/10\n\n{q[2]}\n\n"
    question_text += f"A) {q[3]}\n"
    question_text += f"B) {q[4]}\n"
    question_text += f"C) {q[5]}\n"
    question_text += f"D) {q[6]}"
    
    # Create navigation keyboard
    keyboard = []
    
    if prev_index > 0:
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data=f"back_{prev_index}")])
    
    keyboard.append([InlineKeyboardButton("➡️ Next", callback_data=f"next_{prev_index + 1}")])
    keyboard.append([InlineKeyboardButton("🔄 Reselect Level", callback_data="reselect_level")])
    
    keyboard.append([
        InlineKeyboardButton("A", callback_data=f"answer_A_{prev_index}"),
        InlineKeyboardButton("B", callback_data=f"answer_B_{prev_index}"),
        InlineKeyboardButton("C", callback_data=f"answer_C_{prev_index}"),
        InlineKeyboardButton("D", callback_data=f"answer_D_{prev_index}"),
    ])
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(question_text, reply_markup=reply_markup)


async def handle_next(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle next button."""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    telegram_id = user.id
    
    state = user_quiz_state.get(telegram_id)
    if not state:
        await query.message.reply_text("No active quiz. Use /ChooseLevel to start!")
        return
    
    data = query.data
    next_index = int(data.replace("next_", ""))
    
    questions = state["questions"]
    
    if next_index >= len(questions):
        await complete_quiz(query.message.chat_id, context.bot, telegram_id)
        return
    
    q = questions[next_index]
    
    question_text = f"Question {next_index + 1}/10\n\n{q[2]}\n\n"
    question_text += f"A) {q[3]}\n"
    question_text += f"B) {q[4]}\n"
    question_text += f"C) {q[5]}\n"
    question_text += f"D) {q[6]}"
    
    keyboard = []
    
    if next_index > 0:
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data=f"back_{next_index}")])
    
    keyboard.append([InlineKeyboardButton("➡️ Next", callback_data=f"next_{next_index + 1}")])
    keyboard.append([InlineKeyboardButton("🔄 Reselect Level", callback_data="reselect_level")])
    
    keyboard.append([
        InlineKeyboardButton("A", callback_data=f"answer_A_{next_index}"),
        InlineKeyboardButton("B", callback_data=f"answer_B_{next_index}"),
        InlineKeyboardButton("C", callback_data=f"answer_C_{next_index}"),
        InlineKeyboardButton("D", callback_data=f"answer_D_{next_index}"),
    ])
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(question_text, reply_markup=reply_markup)


async def handle_reselect_level(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle reselect level button."""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    telegram_id = user.id
    
    # Clear quiz state
    if telegram_id in user_quiz_state:
        del user_quiz_state[telegram_id]
    
    # Show level selection
    keyboard = [
        [InlineKeyboardButton("Easy", callback_data="level_Easy")],
        [InlineKeyboardButton("Middle", callback_data="level_Middle")],
        [InlineKeyboardButton("Next", callback_data="level_Next")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.reply_text(
        "Choose your level:", reply_markup=reply_markup
    )


async def username_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /UserName command - show current user's name and ID."""
    user = update.message.from_user
    telegram_id = user.id

    existing_user = get_user_by_telegram_id(telegram_id)

    if existing_user:
        await update.message.reply_text(
            f"Name: {existing_user[2]}\nID: {existing_user[3]}\n"
            f"Current Level: {existing_user[4]}"
        )
    else:
        await update.message.reply_text(
            "You are not registered yet. Type /start to register!"
        )


async def choose_level_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /ChooseLevel command - show level selection menu."""
    user = update.message.from_user
    telegram_id = user.id

    existing_user = get_user_by_telegram_id(telegram_id)

    if not existing_user:
        await update.message.reply_text(
            "You are not registered yet. Type /start to register!"
        )
        return ConversationHandler.END

    # Create level selection keyboard
    keyboard = [
        [InlineKeyboardButton("Easy", callback_data="level_Easy")],
        [InlineKeyboardButton("Middle", callback_data="level_Middle")],
        [InlineKeyboardButton("Next", callback_data="level_Next")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "Please choose your level:", reply_markup=reply_markup
    )
    return WAITING_FOR_LEVEL_SELECTION


async def scores_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /Scores command - show scoreboard."""
    users = get_all_users_scores()

    if not users:
        await update.message.reply_text("No scores yet. Be the first to play!")
        return

    # Build scoreboard message
    message = "🏆 *Scoreboard*\n\n"
    message += "━━━━━━━━━━━━━━━━━━━━━\n"
    message += f"{'Name':<15} {'ID':<8} {'Level':<8} {'Score':<6}\n"
    message += "━━━━━━━━━━━━━━━━━━━━━\n"

    for i, user_data in enumerate(users, 1):
        name, unique_id, level, total_score, date = user_data
        # Truncate name if too long
        name_display = name[:12] + "..." if len(name) > 12 else name
        message += f"{name_display:<15} {unique_id:<8} {level:<8} {total_score:<6}\n"

    message += "━━━━━━━━━━━━━━━━━━━━━"

    await update.message.reply_text(message, parse_mode="Markdown")


# Add delete user function
def delete_user(telegram_id):
    """Delete user from database."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    conn.close()


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /About command - show bot information."""
    about_text = """
*Py_Q_Bot* 📚

A Python quiz bot to test your programming knowledge!

*Features:*
• User registration with unique ID
• Three difficulty levels: Easy, Middle, Next
• 10 questions per level
• Score tracking
• Global scoreboard

*Commands:*
/start - Start the bot
/UserName - Show your profile
/ChooseLevel - Select quiz level
/Scores - View scoreboard
/delete - Delete your account
/About - Bot information

*Levels:*
• Easy: Basic Python syntax, variables, data types
• Middle: Loops, functions, lists, dictionaries
• Next: OOP, decorators, generators, error handling

Good luck! 🚀
"""
    await update.message.reply_text(about_text, parse_mode="Markdown")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    help_text = """
*Available Commands:*

/start - Begin using the bot
/UserName - View your profile
/ChooseLevel - Select quiz level
/Scores - View scoreboard
/delete - Delete your account
/About - Bot information
/help - Show this help message

*How to play:*
1. Use /start to register
2. Enter your name
3. Choose a difficulty level
4. Answer 10 questions
5. Try other levels or check /Scores!
"""
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /delete command - delete user account."""
    user = update.message.from_user
    telegram_id = user.id
    
    # Check if user exists
    existing_user = get_user_by_telegram_id(telegram_id)
    
    if not existing_user:
        await update.message.reply_text("You are not registered yet. Type /start to register!")
        return
    
    # Delete user
    delete_user(telegram_id)
    
    await update.message.reply_text(
        "Your account has been deleted! 👋\n\n"
        "To play again, type /start to register!"
    )


async def handle_greetings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle greeting messages."""
    user = update.message.from_user
    telegram_id = user.id
    user_text = update.message.text.strip().lower()
    
    # Check for greetings
    greetings = ["hi", "hello", "မင်္ဂလာပါ", "hi မင်္ဂလာပါ", "hello!", "hi!", "hey", "hey!"]
    
    if user_text in greetings:
        # Check if user is registered
        existing_user = get_user_by_telegram_id(telegram_id)
        
        if existing_user:
            await update.message.reply_text(
                f"Welcome back, {existing_user[2]}! 👋\n\n"
                f"Your ID: {existing_user[3]}\n\n"
                "Type /ChooseLevel to start a quiz or /Scores to see rankings!"
            )
        else:
            # New user - redirect to registration
            await update.message.reply_text(
                "Hello! Welcome to Py_Q_Bot! 🎉\n\n"
                "I don't know you yet. Please type /start to register!"
            )
        return
    
    # For any other message, check if user is in conversation
    if telegram_id in user_quiz_state:
        # User is taking a quiz, ignore other messages
        return
    
    # User registered but not in quiz
    existing_user = get_user_by_telegram_id(telegram_id)
    if existing_user:
        await update.message.reply_text(
            f"Hi {existing_user[2]}! 👋\n\n"
            "Type /ChooseLevel to start a quiz or /help for more options!"
        )


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors."""
    logger.error(f"Error: {context.error}")
    if update and update.message:
        await update.message.reply_text("An error occurred. Please try again.")
    elif update and update.callback_query and update.callback_query.message:
        await update.callback_query.message.reply_text("An error occurred. Please try again.")


# Main function
def main():
    """Run the bot."""
    # Initialize database
    init_database()
    
    # Load Myanmar dataset
    print("Loading Myanmar dataset...")
    load_myanmar_dataset()
    
    # Get token from environment or use provided one
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "8394724288:AAFGXAsbnvddvdCh_CQeq2CBQ9gGSP_FMQo")

    # Create application
    application = Application.builder().token(token).build()

    # Create conversation handler for registration
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start_command)],
        states={
            WAITING_FOR_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_name)
            ],
            WAITING_FOR_LEVEL_SELECTION: [
                CallbackQueryHandler(level_selection_callback, pattern="^level_")
            ],
            WAITING_FOR_ANSWER: [
                CallbackQueryHandler(answer_callback, pattern="^answer_")
            ],
        },
        fallbacks=[CommandHandler("start", start_command)],
    )

    # Add handlers
    application.add_handler(conv_handler)
    
    # Message handler for greetings and non-command messages
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_greetings))
    
    application.add_handler(CommandHandler("UserName", username_command))
    application.add_handler(CommandHandler("ChooseLevel", choose_level_command))
    application.add_handler(CommandHandler("Scores", scores_command))
    application.add_handler(CommandHandler("About", about_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("delete", delete_command))
    application.add_handler(CallbackQueryHandler(level_selection_callback, pattern="^level_"))
    application.add_handler(CallbackQueryHandler(answer_callback, pattern="^answer_"))
    application.add_handler(CallbackQueryHandler(handle_level_change, pattern="^level_change"))
    application.add_handler(CallbackQueryHandler(handle_view_scores, pattern="^view_scores"))
    application.add_handler(CallbackQueryHandler(handle_back, pattern="^back_"))
    application.add_handler(CallbackQueryHandler(handle_next, pattern="^next_"))
    application.add_handler(CallbackQueryHandler(handle_reselect_level, pattern="^reselect_level"))

    # Add error handler
    application.add_error_handler(error_handler)

    # Start polling
    print("Bot is running...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()