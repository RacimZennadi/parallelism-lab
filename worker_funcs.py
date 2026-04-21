import re
from collections import Counter
import os

def tokenize(text):
    text = text.lower()
    words = re.findall(r'\b[a-z]+\b', text)
    return words

def map_chunk(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()

    words = tokenize(text)
    local_count = Counter(words)
    return local_count

def reduce_dicts(dict_list):
    global_count = Counter()
    for local_dict in dict_list:
        global_count.update(local_dict)
    return global_count
