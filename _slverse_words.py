"""On-screen word replacement for slverse (replace_words).

Sign-language Bible videos show some words as text in the picture, mostly
names ("Jacob" at the bottom left while it is signed). This module holds the
parts that need no video: reading tesseract's output, matching what was read
to the verse text, finding the same name in the other language without AI,
and the glossary of answers the user gave. Ported from the VerseCast iOS app
(WordMatcher / WordDictionary).
"""
from __future__ import annotations

import html
import json
import os
import re
import unicodedata
from pathlib import Path

PRONUNCIATION_MARKS = ("′", "ʹ", "ˈ", "·")


# --- text helpers -----------------------------------------------------------

def key(text):
    """Case-, accent- and punctuation-free form: "Gia-cốp" -> "giacop"."""
    text = str(text).replace("đ", "d").replace("Đ", "D")
    folded = unicodedata.normalize("NFKD", text).casefold()
    return "".join(ch for ch in folded if ch.isalnum() and not unicodedata.combining(ch))


def clean(text):
    """Drop the English NWT pronunciation marks: Reu′ben, Sim′e·on -> Reuben, Simeon."""
    for mark in PRONUNCIATION_MARKS:
        text = text.replace(mark, "")
    return text


def spaced(text):
    """A space after ; , . : ! ? when a letter follows straight away."""
    return re.sub(r"([;,.:!?])(?=[^\W\d_])", r"\1 ", text)


def _strip_punct(word):
    return word.strip("".join(ch for ch in map(chr, range(0x20, 0x7F)) if not ch.isalnum() and ch != "-") + "“”‘’«»¿¡…—–")


def tokens(text):
    """Words without surrounding punctuation (hyphens inside names stay)."""
    out = []
    for piece in spaced(clean(text)).split():
        word = _strip_punct(piece).strip("-")
        if word:
            out.append(word)
    return out


def skeleton(text):
    """Rough sound of a name, so "Jacob" ~ "Gia-cốp", "Judá" ~ "Giu-đa"."""
    k = key(text)
    for old, new in (("gi", "j"), ("ph", "f"), ("th", "t"), ("kh", "k"), ("ch", "k"), ("qu", "k"),
                     ("c", "k"), ("q", "k"), ("x", "s"), ("z", "s"), ("y", "i"), ("w", "u"), ("h", "")):
        k = k.replace(old, new)
    out = []
    for ch in k:
        if not out or out[-1] != ch:
            out.append(ch)
    return "".join(out)


def ratio(a, b):
    """1 = same, 0 = completely different (edit distance)."""
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        row = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            row[j] = min(previous[j] + 1, row[j - 1] + 1, previous[j - 1] + (ca != cb))
        previous = row
    return 1 - previous[-1] / max(len(a), len(b))


def is_number(text):
    return any(ch.isdigit() for ch in text) and all(ch.isdigit() or not ch.isalnum() for ch in text)


def plain_verse_html(content):
    """Verse text from jw.org's verse HTML, without verse numbers, footnote
    (*) and cross-reference (+) links."""
    text = re.sub(r'<a[^>]*class="[^"]*(?:footnoteLink|xrefLink)[^"]*"[^>]*>.*?</a>', " ", content, flags=re.S)
    text = re.sub(r'<(span|strong|sup)[^>]*class="[^"]*(?:verseNum|chapterNum)[^"]*"[^>]*>.*?</\1>', " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(html.unescape(text).replace("\xa0", " ").split())


# --- correcting what OCR read ---------------------------------------------------

def best_match(ocr, verse):
    """(words of `verse` that best match the OCR text, score 0..1):
    "Jac0b" -> "Jacob". The OCR text itself when nothing is close (< 0.7)."""
    words = tokens(verse)
    target = key(clean(ocr))
    if not words or not target:
        return ocr, 0.0
    count = max(len(ocr.split()), 1)
    best_text, best_score = ocr, 0.0
    for length in range(max(count - 1, 1), count + 2):
        for start in range(0, len(words) - length + 1):
            candidate = " ".join(words[start:start + length])
            score = ratio(key(candidate), target)
            if score > best_score:
                best_text, best_score = candidate, score
    return (best_text, best_score) if best_score >= 0.7 else (ocr, best_score)


# --- names ---------------------------------------------------------------------

def name_units(text):
    """Runs of capitalised words, each name once, as (text, sentence_start).
    sentence_start: the word only ever starts a sentence ("Sau", "Khi",
    "Estos" are not names)."""
    units, current, current_start, at_start = [], [], False, True
    for raw in spaced(clean(text)).split():
        word = _strip_punct(raw).strip("-")
        if word and word[0].isupper():
            if not current:
                current_start = at_start
            current.append(word)
        elif current:
            units.append((" ".join(current), current_start))
            current = []
        if word:
            at_start = False
        if raw and raw[-1] in ".,!?:;":
            if current:
                units.append((" ".join(current), current_start))
                current = []
            if raw[-1] != ",":
                at_start = True
    if current:
        units.append((" ".join(current), current_start))
    split_units = []
    for text_, start in units:
        words = text_.split(" ")
        if start and len(words) > 1:
            split_units += [(words[0], True), (" ".join(words[1:]), False)]
        else:
            split_units.append((text_, start))
    order, merged = [], {}
    for text_, start in split_units:
        k = key(text_)
        if k in merged:
            merged[k] = (merged[k][0], merged[k][1] and start)
        else:
            merged[k] = (text_, start)
            order.append(k)
    return [merged[k] for k in order]


def verses_containing(name, chapter):
    """Verse numbers of `chapter` ({verse: text}) holding `name` as whole words."""
    wanted = [key(w) for w in tokens(name)]
    found = set()
    if not wanted:
        return found
    for verse, text in chapter.items():
        words = [key(w) for w in tokens(text)]
        for start in range(0, len(words) - len(wanted) + 1):
            if words[start:start + len(wanted)] == wanted:
                found.add(verse)
                break
    return found


def match_names(a, b, source_prints=(), target_prints=()):
    """Pair source names with target names ({index_a: index_b}) by where they
    appear in the chapter and how they sound; the last unpaired real name on
    each side belongs together ("Egipto" = "Ai Cập")."""
    def overlap(i, j):
        if i >= len(source_prints) or j >= len(target_prints):
            return 0.0
        x, y = source_prints[i], target_prints[j]
        return len(x & y) / len(x | y) if x and y else 0.0

    candidates = []
    for i, (a_text, a_start) in enumerate(a):
        overlaps = [overlap(i, j) for j in range(len(b))]
        ranked = sorted(overlaps, reverse=True)
        best = ranked[0] if ranked else 0
        second = ranked[1] if len(ranked) > 1 else 0
        spread = len(source_prints[i]) if i < len(source_prints) else 0
        for j, (b_text, b_start) in enumerate(b):
            sound = ratio(skeleton(a_text), skeleton(b_text))
            place = overlaps[j]
            needed = 0.6 if (a_start or b_start) else 0.35
            unique = spread >= 2 and place == best and place >= 0.5 and place - second >= 0.3 and not a_start and not b_start
            if unique or (sound >= needed and (place == 0 or place >= 0.5)):
                candidates.append((sound + place * 2, i, j))
    pairs, used = {}, set()
    for _, i, j in sorted(candidates, reverse=True):
        if i not in pairs and j not in used:
            pairs[i] = j
            used.add(j)
    left_a = [i for i in range(len(a)) if i not in pairs and not a[i][1]]
    left_b = [j for j in range(len(b)) if j not in used and not b[j][1]]
    if len(left_a) == 1 and len(left_b) == 1:
        pairs[left_a[0]] = left_b[0]
    return pairs


def sound_match(word, units):
    """The target name that sounds most like `word` (>= 0.6), else None."""
    sound = skeleton(clean(word))
    if len(sound) < 3:
        return None
    scored = [(ratio(sound, skeleton(text)), text) for text, start in units if not start]
    if not scored:
        return None
    score, text = max(scored)
    return text if score >= 0.6 else None


def replacement(word, source_verse, target_verse, source_chapter=None, target_chapter=None):
    """The target-language form of `word` (already corrected), or None.
    Numbers stay; a line holding several names gets each one replaced."""
    if is_number(word):
        return word
    source_units, target_units = name_units(source_verse), name_units(target_verse)
    if not source_units or not target_units:
        return None
    pairs = match_names(
        source_units, target_units,
        [verses_containing(text, source_chapter or {}) for text, _ in source_units],
        [verses_containing(text, target_chapter or {}) for text, _ in target_units],
    )

    def lookup(piece):
        k = key(clean(piece))
        if not k:
            return None
        index = next((n for n, (text, _) in enumerate(source_units) if key(text) == k), None)
        if index is None:
            index = next((n for n, (text, _) in enumerate(source_units) if k in key(text) or key(text) in k), None)
        if index is None or index not in pairs:
            return None
        return target_units[pairs[index]][0]

    pieces = tokens(word)
    if len(pieces) > 1:
        # A list of names on one line ("Rubén Simeón"): each one, when two or
        # more are names of this verse.
        hits = [lookup(piece) for piece in pieces]
        if sum(hit is not None for hit in hits) >= 2:
            return " ".join(hit or piece for hit, piece in zip(hits, pieces))
    whole = lookup(word)
    if whole:
        return whole
    heard = sound_match(word, target_units)
    if heard:
        return heard
    if len(pieces) < 2:
        return None
    found, out = False, []
    for piece in pieces:
        hit = lookup(piece)
        found = found or bool(hit)
        out.append(hit or piece)
    return " ".join(out) if found else None


# --- glossary -------------------------------------------------------------------

class Glossary:
    """Answers the user gave, per language pair ("S>VT": {"jacob": "Gia-cốp"}).
    Always used before any guessing; kept in a small JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            self.data = {}

    def lookup(self, word, source, target):
        return self.data.get(f"{source.upper()}>{target.upper()}", {}).get(key(clean(word)))

    def set(self, word, value, source, target):
        pair = self.data.setdefault(f"{source.upper()}>{target.upper()}", {})
        value = value.strip()
        if value:
            pair[key(clean(word))] = value
        else:
            pair.pop(key(clean(word)), None)

    def remove(self, word, source, target):
        return self.data.get(f"{source.upper()}>{target.upper()}", {}).pop(key(clean(word)), None) is not None

    def items(self):
        for pair, entries in sorted(self.data.items()):
            for word, value in sorted(entries.items()):
                yield pair, word, value

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        partial = self.path.with_name(self.path.name + ".part")
        partial.write_text(json.dumps(self.data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(partial, self.path)


def parse_words_arg(value):
    """--words "Jacob=Gia-cốp, Rubén=Ru-bên" -> [("Jacob", "Gia-cốp"), ...]."""
    pairs = []
    for item in re.split(r"[,;]", value or ""):
        if "=" in item:
            word, _, replacement_text = item.partition("=")
            if word.strip():
                pairs.append((word.strip(), replacement_text.strip()))
    return pairs


# --- tesseract ----------------------------------------------------------------

TESSERACT_LANGS = {
    "en": "eng", "es": "spa", "pt": "por", "fr": "fra", "de": "deu", "it": "ita", "nl": "nld", "id": "ind",
    "vi": "vie", "ru": "rus", "pl": "pol", "ja": "jpn", "ko": "kor", "zh": "chi_sim", "ar": "ara", "he": "heb",
    "tl": "tgl", "th": "tha", "tr": "tur", "uk": "ukr", "ro": "ron", "cs": "ces", "hu": "hun", "sw": "swa",
}


def parse_tesseract_tsv(tsv, min_confidence=55):
    """Lines from `tesseract ... tsv`: [(text, (x, y, w, h), confidence)].
    Words are joined per (block, paragraph, line); low-confidence lines and
    lines without letters are dropped."""
    lines = {}
    for row in tsv.splitlines()[1:]:
        cols = row.split("\t")
        if len(cols) < 12 or cols[0] != "5":
            continue
        text = cols[11].strip()
        try:
            conf = float(cols[10])
            x, y, w, h = (int(cols[i]) for i in (6, 7, 8, 9))
        except ValueError:
            continue
        if not text or conf < 0:
            continue
        line = lines.setdefault((cols[2], cols[3], cols[4]), {"words": [], "boxes": [], "confs": []})
        line["words"].append(text)
        line["boxes"].append((x, y, w, h))
        line["confs"].append(conf)
    out = []
    for line in lines.values():
        text = " ".join(line["words"])
        conf = sum(line["confs"]) / len(line["confs"])
        if conf < min_confidence or not any(ch.isalpha() for ch in text) or len(key(text)) < 2:
            continue
        x0 = min(b[0] for b in line["boxes"])
        y0 = min(b[1] for b in line["boxes"])
        x1 = max(b[0] + b[2] for b in line["boxes"])
        y1 = max(b[1] + b[3] for b in line["boxes"])
        out.append((text, (x0, y0, x1 - x0, y1 - y0), conf))
    return out


def box_overlap(a, b):
    """Intersection over the smaller box (0..1)."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    w = min(ax + aw, bx + bw) - max(ax, bx)
    h = min(ay + ah, by + bh) - max(ay, by)
    if w <= 0 or h <= 0:
        return 0.0
    return (w * h) / max(1, min(aw * ah, bw * bh))
