import torch
from torch import nn
from torch.nn import functional as F

from .encoding import TAGS


PHOBERT_DECODER = "viterbi_bio_trim"


def trace_viterbi(current, history, mask):
    result = current.new_zeros(mask.shape)
    for index in range(mask.shape[1] - 1, 0, -1):
        active = mask[:, index]
        result[:, index] = torch.where(active, current, 0)
        previous = history[index - 1].gather(1, current.unsqueeze(1)).squeeze(1)
        current = torch.where(active, previous, current)
    result[:, 0] = current
    return result


@torch.no_grad()
def viterbi_bio(emissions, mask):
    emissions = emissions.float()
    score = emissions[:, 0].clone()
    score[:, 2::2] = -torch.inf
    begins = torch.arange(1, score.shape[1], 2, device=score.device)
    history = []
    for index in range(1, emissions.shape[1]):
        # O và B nhận mọi nhãn trước. I chỉ nhận B hoặc I cùng loại.
        best, previous = score.max(dim=1, keepdim=True)
        from_begin, from_inside = score[:, 1::2], score[:, 2::2]
        step = best.expand_as(score).clone()
        step[:, 2::2] = torch.maximum(from_begin, from_inside)
        trace = previous.expand_as(score).clone()
        trace[:, 2::2] = torch.where(from_inside > from_begin, begins + 1, begins)
        score = torch.where(mask[:, index:index + 1], step + emissions[:, index], score)
        history.append(trace)
    return trace_viterbi(score.argmax(dim=1), history, mask)


class LinearChainCRF(nn.Module):
    def __init__(self):
        super().__init__()
        count = len(TAGS)
        self.start = nn.Parameter(torch.zeros(count))
        self.end = nn.Parameter(torch.zeros(count))
        self.transitions = nn.Parameter(torch.empty(count, count))
        nn.init.uniform_(self.transitions, -0.05, 0.05)
        is_inside = torch.arange(count).gt(0) & torch.arange(count).remainder(2).eq(0)
        allowed = torch.ones(count, count, dtype=torch.bool)
        for current in range(2, count, 2):
            allowed[:, current] = False
            allowed[current - 1:current + 1, current] = True
        self.register_buffer("valid_start", ~is_inside)
        self.register_buffer("valid_transition", allowed)

    def scores(self):
        return (self.start.float().masked_fill(~self.valid_start, -10000), self.end.float(),
                self.transitions.float().masked_fill(~self.valid_transition, -10000))

    def forward(self, emissions, tags, mask):
        emissions = emissions.float()
        start, end, transition = self.scores()
        selected = emissions.gather(2, tags.unsqueeze(-1)).squeeze(-1)
        last_tags = tags.gather(1, (mask.long().sum(1) - 1).unsqueeze(1)).squeeze(1)
        gold = start[tags[:, 0]] + (selected * mask).sum(dim=1) + end[last_tags]
        gold = gold + (transition[tags[:, :-1], tags[:, 1:]] * mask[:, 1:]).sum(dim=1)
        alpha = start + emissions[:, 0]
        for index in range(1, emissions.shape[1]):
            scores = alpha[:, :, None] + transition[None, :, :]
            step = scores.logsumexp(dim=1) + emissions[:, index]
            alpha = torch.where(mask[:, index:index + 1], step, alpha)
        return ((alpha + end).logsumexp(dim=1) - gold).sum() / mask.sum()

    @torch.no_grad()
    def decode(self, emissions, mask):
        emissions = emissions.float()
        start, end, transition = self.scores()
        score = start + emissions[:, 0]
        history = []
        for index in range(1, emissions.shape[1]):
            best, previous = (score[:, :, None] + transition[None, :, :]).max(dim=1)
            score = torch.where(mask[:, index:index + 1], best + emissions[:, index], score)
            history.append(previous)
        return trace_viterbi((score + end).argmax(dim=1), history, mask)


class CharBlock(nn.Module):
    def __init__(self, width, dilation, dropout):
        super().__init__()
        self.convolution = nn.Conv1d(width, width, kernel_size=5, stride=1, padding=2 * dilation, dilation=dilation)
        self.norm = nn.LayerNorm(width)
        self.dropout = nn.Dropout(dropout)

    def forward(self, hidden, mask):
        output = self.convolution(hidden.transpose(1, 2)).transpose(1, 2)
        return self.norm(hidden + self.dropout(F.gelu(output))) * mask


class CharCNNCRF(nn.Module):
    def __init__(self, vocab_size, width=128, dropout=0.15):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, width, padding_idx=0)
        self.dropout = nn.Dropout(dropout)
        self.blocks = nn.ModuleList(CharBlock(width, dilation, dropout) for dilation in (1, 2, 4, 8))
        self.classifier = nn.Linear(width, len(TAGS))
        self.crf = LinearChainCRF()

    def forward(self, char_ids, char_mask):
        hidden = self.dropout(self.embedding(char_ids))
        mask = char_mask.unsqueeze(-1)
        for block in self.blocks:
            hidden = block(hidden, mask)
        return self.classifier(hidden)

    def loss(self, emissions, tags, mask):
        return self.crf(emissions, tags, mask)

    def decode(self, emissions, mask):
        return self.crf.decode(emissions, mask)


class PhoBERTTagger(nn.Module):
    def __init__(self, backbone, vocab_size, positions):
        super().__init__()
        self.backbone = backbone
        self.chars = nn.Embedding(vocab_size, 32, padding_idx=0)
        self.position = nn.Embedding(positions, 16)
        self.classifier = nn.Sequential(nn.Dropout(0.1), nn.Linear(backbone.config.hidden_size + 48, 192),
                                        nn.GELU(), nn.Dropout(0.1), nn.Linear(192, len(TAGS)))

    def forward(self, char_ids, char_mask, token_ids, attention_mask, char_to_token, token_position):
        hidden = self.backbone(input_ids=token_ids, attention_mask=attention_mask).last_hidden_state
        char_hidden = hidden.gather(1, char_to_token.unsqueeze(-1).expand(-1, -1, hidden.shape[-1]))
        features = torch.cat((char_hidden, self.chars(char_ids), self.position(token_position)), dim=-1)
        return self.classifier(features)

    def loss(self, emissions, tags, mask):
        return F.cross_entropy(emissions[mask], tags[mask])

    def decode(self, emissions, mask):
        return viterbi_bio(emissions, mask)
