import unicodedata

import torch


def normalize(text):
    return unicodedata.normalize("NFC", text.casefold())

def encode_texts(texts, alphabet):
    width = max(len(text) for text in texts)
    encoded = [[alphabet.get(char, 1) for char in text] + [0] * (width - len(text)) for text in texts]
    return torch.tensor(encoded, dtype=torch.long)
