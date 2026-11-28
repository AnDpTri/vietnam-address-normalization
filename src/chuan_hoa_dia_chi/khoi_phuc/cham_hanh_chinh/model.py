import math

import torch
from torch import nn
from torch.nn import functional as F


class CharMatcher(nn.Module):
    def __init__(self, vocabulary_size):
        super().__init__()
        self.embedding = nn.Embedding(vocabulary_size, 48, padding_idx=0)
        self.local = nn.Conv1d(48, 80, 3, padding=1)
        self.context = nn.Conv1d(80, 80, 5, padding=2)
        self.projection = nn.Linear(160, 80)
        self.log_scale = nn.Parameter(torch.tensor(math.log(16.0)))

    def encode(self, text):
        valid = text.ne(0).unsqueeze(1)
        features = self.embedding(text).transpose(1, 2)
        features = F.gelu(self.local(features)).masked_fill(~valid, 0)
        features = features + F.gelu(self.context(features)).masked_fill(~valid, 0)
        max_pool = features.masked_fill(~valid, -torch.inf).amax(dim=-1)
        mean_pool = features.sum(dim=-1) / valid.sum(dim=-1).clamp_min(1)
        return F.normalize(self.projection(torch.cat((max_pool, mean_pool), dim=1)), dim=1)

    def score(self, query_vectors, candidate_vectors, valid):
        dots = torch.bmm(candidate_vectors, query_vectors.unsqueeze(-1)).squeeze(-1)
        return (dots * self.log_scale.exp().clamp(max=60)).masked_fill(~valid, -torch.inf)
