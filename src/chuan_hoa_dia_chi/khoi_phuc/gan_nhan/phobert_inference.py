from pathlib import Path

import torch
from torch.nn.utils.rnn import pad_sequence

from .encoding import TAGS, decode_bio, encode_chars, trim_span_edges
from .inference import DoanDiaChi
from .model import PHOBERT_DECODER, PhoBERTTagger
from .phobert_input import MODEL_REVISION, POSITIONS, PhoInput, assets


class PhoBERTGanNhan:
    def __init__(self, model, alphabet, encoder, device, fp16):
        self.model = model
        self.alphabet = alphabet
        self.encoder = encoder
        self.device = torch.device(device)
        self.fp16 = fp16

    @classmethod
    def tu_checkpoint(cls, path, asset_directory, device="cpu", *, fp16=False):
        from transformers import AutoConfig, AutoModel

        checkpoint = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
        settings = checkpoint["settings"]
        pretrained = settings["pretrained"]
        if (settings["model"] != "phobert" or settings.get("decoder") != PHOBERT_DECODER
                or pretrained["revision"] != MODEL_REVISION or pretrained["tokenizer"] != "PhobertTokenizer"
                or tuple(checkpoint["tags"]) != TAGS):
            raise ValueError("Checkpoint không khớp PhoBERT + Viterbi hoặc bộ nhãn")
        alphabet = checkpoint["char_vocab"]
        model_dir, segmenter_dir = assets(Path(asset_directory).resolve(), include_weights=False)
        encoder = PhoInput(model_dir, segmenter_dir)
        config = AutoConfig.from_pretrained(model_dir, trust_remote_code=False)
        if len(encoder.tokenizer) != config.vocab_size:
            raise ValueError("Từ điển PhoBERT không khớp bảng embedding")
        backbone = AutoModel.from_config(config, add_pooling_layer=False, trust_remote_code=False)
        model = PhoBERTTagger(backbone, len(alphabet) + 2, POSITIONS)
        model.load_state_dict(checkpoint["state_dict"])
        return cls(model.to(device).eval(), alphabet, encoder, device, fp16)

    def gan_nhan(self, text):
        return self.gan_nhan_nhieu([text])[0]

    @torch.inference_mode()
    def gan_nhan_nhieu(self, texts):
        if not texts:
            return []
        chars = []
        tokens = []
        mapping = []
        positions = []
        for text in texts:
            token_ids, char_to_token, token_position = self.encoder.encode(text) if text else ([0, 2], [0], [0])
            chars.append(torch.tensor(encode_chars(text, self.alphabet) or [0], dtype=torch.long))
            tokens.append(torch.tensor(token_ids, dtype=torch.long))
            mapping.append(torch.tensor(char_to_token, dtype=torch.long))
            positions.append(torch.tensor(token_position, dtype=torch.long))

        char_ids = pad_sequence(chars, batch_first=True).to(self.device)
        char_mask = char_ids.ne(0)
        token_ids = pad_sequence(tokens, batch_first=True, padding_value=1).to(self.device)
        lengths = torch.tensor([len(ids) for ids in tokens], device=self.device)
        attention_mask = torch.arange(token_ids.shape[1], device=self.device)[None, :] < lengths[:, None]
        char_to_token = pad_sequence(mapping, batch_first=True).to(self.device)
        token_position = pad_sequence(positions, batch_first=True).to(self.device)
        with torch.autocast(device_type=self.device.type, dtype=torch.float16, enabled=self.fp16):
            emissions = self.model(char_ids, char_mask, token_ids, attention_mask, char_to_token, token_position)
        tags = self.model.decode(emissions, char_mask).tolist()
        return [
            [DoanDiaChi(start, end, label, text[start:end])
             for start, end, label in trim_span_edges(text, decode_bio(prediction[:len(text)]))]
            for text, prediction in zip(texts, tags, strict=True)
        ]
