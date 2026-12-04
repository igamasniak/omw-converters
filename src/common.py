import csv
import json
import re
from collections import defaultdict


def clean_text(text):
    return re.sub(r'\s+', ' ', re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text or '')).strip()


class IliResolver:
    def __init__(self, cili_path='data/cili.tsv'):
        self._mapper = None
        self.lookup = {}
        self.pos_30 = {}
        with open(cili_path, encoding='utf-8') as f:
            for row in csv.DictReader(f, delimiter='\t'):
                offset, pos = row['origin'][8:16], row['origin'][17:18]
                key = (offset, 'a' if pos == 's' else pos)
                self.lookup[key] = row['ili_id']
                self.pos_30[key] = pos

    @property
    def mapper(self):
        if self._mapper is None:
            from WordNetMapper import WordNetMapper
            self._mapper = WordNetMapper()
        return self._mapper

    def get(self, offset, pos, version='30'):
        if not str(offset).isdigit():
            return ''
        offset = f'{int(offset):08d}'
        pos = 'a' if pos == 's' else pos
        if version != '30':
            try:
                offset, _ = self.mapper.map_offset_to_offset(offset, version, '30')
            except Exception:
                return ''
        return self.lookup.get((offset, pos), '')

    def pwn_pos(self, offset, pos):
        pos = 'a' if pos == 's' else pos
        return self.pos_30.get((f'{int(offset):08d}', pos), pos)


def make_synset(synset_id, pos, ili='', definition='', examples=None, semfield='', relations=None):
    return {
        'id': synset_id,
        'ili': ili,
        'pos': pos,
        'definition': clean_text(definition),
        'examples': list(dict.fromkeys(clean_text(e) for e in examples or [] if clean_text(e))),
        'semfield': clean_text(semfield),
        'relations': relations or []
    }


def build_output(meta, synsets, senses):
    entries = defaultdict(list)
    for lemma, pos, synset_id in senses:
        lemma = clean_text(lemma)
        if lemma and synset_id in synsets and synset_id not in entries[(lemma, pos)]:
            entries[(lemma, pos)].append(synset_id)
    return {
        'meta': meta,
        'synsets': list(synsets.values()),
        'lexical_entries': [
            {'id': i, 'lemma': lemma, 'pos': pos, 'senses': ids}
            for i, ((lemma, pos), ids) in enumerate(entries.items())
        ]
    }


def save_output(result, name):
    path = f'data/jsons/{name}_standard.json'
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=4, ensure_ascii=False)
    print(f'Done: {path}')
    print(f"Synsets: {len(result['synsets'])}")
    print(f"Lexical entries: {len(result['lexical_entries'])}")
    print(f"Synsets with ILI: {sum(1 for s in result['synsets'] if s['ili'])}")