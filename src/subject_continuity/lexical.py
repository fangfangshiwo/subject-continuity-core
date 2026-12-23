"""Question retrieval against the existing word / single-Han-character FTS index."""

from __future__ import annotations

import re
from dataclasses import dataclass

_HAN = r"\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
_PARTS = re.compile(rf"[{_HAN}]+|[^\W_{_HAN}]+")
_IS_HAN = re.compile(rf"[{_HAN}]")
_CODE = re.compile(r"[a-z0-9]+(?:[-_.][a-z0-9]+)*")

# Split on conversational scaffolding, never on a list of subjects or answers.
# Keep intact text for literal matching, including words containing a separator.
_SEPARATOR = re.compile(
    r"请问|告诉我|帮我|还记得|记不记得|记得|知道|一下|之前说过|之前|上次|那个|这个|"
    r"我想问|我想找|能不能|可不可以|我们|你们|提到过|告诉过|有没有|"
    r"什么时候|哪一个|哪一|哪天|哪里|哪儿|哪个|多少|什么|怎么|如何|是谁|谁是|"
    r"多[大小高低宽窄长短厚薄深浅轻重远近快慢久贵]|来着|[吗呢呀啊嘛吧的了是在哪谁几]"
)
_FUNCTION_WORDS = (
    "a an the and or to of for in on at as by from with it its this that my our your "
    "i you we me us do did does can could would will was were is are be have has had "
    "what where when why who which how please tell remind remember now again still just"
)
_STOP = frozenset(_FUNCTION_WORDS.split())
_MAX_FEATURES = 48


def _features(text: str) -> tuple[str, ...]:
    """Keep adjacent Han pairs and whole words, not isolated letters of a phrase."""
    features: dict[str, None] = {}
    for part in _PARTS.findall(text):
        if _IS_HAN.match(part):
            for segment in _SEPARATOR.split(part):
                for i in range(len(segment) - 1):
                    features[segment[i : i + 2]] = None
        elif part not in _STOP:
            features[part] = None
    terms = tuple(features)
    if len(terms) > _MAX_FEATURES:
        # Bound the SQLite expression, retaining both ends of a long question.
        half = _MAX_FEATURES // 2
        return terms[:half] + terms[-half:]
    return terms


def _identifiers(text: str) -> frozenset[str]:
    return frozenset(
        code
        for code in _CODE.findall(text)
        if not code.isdigit() and any(c.isdigit() for c in code)
    )


@dataclass(frozen=True)
class LexicalQuery:
    literal: str
    terms: tuple[str, ...]
    identifiers: frozenset[str]
    qualifier: frozenset[str]
    attribute: frozenset[str]

    @classmethod
    def parse(cls, text: str) -> LexicalQuery:
        literal = text.strip().casefold()
        terms = _features(literal)
        if not terms:
            parts = [
                s
                for part in _PARTS.findall(literal)
                for s in _SEPARATOR.split(part)
                if _IS_HAN.fullmatch(s) and s not in "我你他她它这那有要去"
            ]
            if len(parts) == 1:
                terms = (parts[0],)
            elif _PARTS.fullmatch(literal) and literal not in _STOP:
                terms = (literal[:64],)

        # A possessive question needs evidence for the qualifier and the attribute
        # in the same record. Do not join facts from two similar subjects.
        # Restrict this check to adjacent phrases within a single clause.
        phrase = next((p for p in _PARTS.findall(literal) if "的" in p[1:-1]), "")
        left, _, right = phrase.rpartition("的")
        qualifier = frozenset(_features(_SEPARATOR.split(left)[-1])).intersection(terms)
        attribute = frozenset(_features(right)).intersection(terms) - qualifier
        return cls(literal, terms, _identifiers(literal), qualifier, attribute)

    def expressions(self) -> tuple[str, ...]:
        # All parts are alphanumeric. Quoting keeps FTS operators out of the input.
        phrases = []
        for term in self.terms:
            if _IS_HAN.match(term):
                phrases.append('"' + " ".join(term) + '"')
            elif term.isalpha() and len(term) >= 3:
                phrases.append(f'("{term}" OR "{term}s")')
            else:
                phrases.append(f'"{term}"')
        # Match identifiers before truncation, even if a component is a stop word.
        required = " AND ".join(f'"{code}"' for code in sorted(self.identifiers)[:_MAX_FEATURES])
        prefix = f"{required} AND " if required else ""
        # Reserve a separate shortlist for complete coverage before broadening.
        return tuple(
            dict.fromkeys(
                prefix + "(" + operator.join(phrases) + ")" for operator in (" AND ", " OR ")
            )
        )

    def allows(self, content: str) -> bool:
        return not self.identifiers or self.identifiers <= _identifiers(content.casefold())

    def score(self, content: str) -> tuple[bool, int] | None:
        if not self.allows(content):
            return None
        text = content.casefold()
        words = set(_PARTS.findall(text))
        hits = set()
        for term in self.terms:
            if _IS_HAN.match(term):
                if term in text:
                    hits.add(term)
            elif term in words or (term.isalpha() and len(term) >= 3 and term + "s" in words):
                hits.add(term)
            elif any(char.isdigit() for char in term):
                # Do not silently substitute a different number or identifier.
                return None
        if self.identifiers or len(hits) == len(self.terms):
            return self.literal in text, len(hits)
        if not hits or len(hits) * 3 < len(self.terms):
            return None
        if len(hits) == 1 and len(self.terms) >= 3:
            return None
        # Whole words carry more information than overlapping Han pairs.
        # A partial phrase alone should not win on an unrelated modifier.
        if not _IS_HAN.search(self.literal) and len(hits) * 2 <= len(self.terms):
            return None
        if (
            self.qualifier
            and self.attribute
            and (len(self.qualifier & hits) * 2 < len(self.qualifier) or not self.attribute & hits)
        ):
            return None
        return False, len(hits)
