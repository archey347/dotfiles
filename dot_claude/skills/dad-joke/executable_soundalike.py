#!/usr/bin/env python3
"""Find words and phrases that sound like the given ones, as raw material for puns.

For each input word or phrase, prints:
  same      words that sound identical (homophones: flour -> flower)
  close     words that differ only in an unstressed vowel, which speech blurs
  split     other ways to carve the same sounds into words (ice cream -> I scream)
  inside    longer words with the input's sounds hidden in them (tern -> intern)

With --phrase, also looks for each input's sounds inside familiar phrases, across
word boundaries, and prints the phrase with the input swapped in: knead in
"I need you" -> "I knead you". Phrases are where the best puns hide, and no
dictionary lists them, so the caller supplies them.

With --random N, looks nothing up: prints N sound-alike links drawn at random
from the whole dictionary, then every link hiding in the --phrase phrases
("know your place" -> "know your plaice").

Stressed vowels must match exactly, because that is where a listener hears the
difference (feather is not father). Pronunciations come from espeak-ng over the
en_GB hunspell word list, cached on first run. It finds candidates only;
deciding whether both senses are familiar enough to carry a joke is the
caller's job.
"""

import argparse
import datetime
import os
import random
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

DICT = Path("/usr/share/hunspell/en_GB.dic")
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "claude/dad-joke/phonemes-v2.tsv"
STRESS = str.maketrans("", "", "',%=;")
WEAK = {"I", "@", "V", "i", "I2", "@2", "a#", "I#", "3", "U", "@L"}
# espeak stresses every word said alone, but these lose their stress in running speech.
FUNCTION_WORDS = {"a", "an", "the", "us", "of", "to", "for", "and", "or", "but", "at", "as",
                  "in", "on", "is", "was", "can", "you", "your", "her", "him", "them", "some",
                  "from", "than", "that", "are", "be", "have", "has", "had", "do", "does",
                  "me", "we", "he", "she", "it", "his", "my", "by", "with", "will", "would"}
EXTRA_WORDS = ["a", "i", "o"]
# Lines are "<YYYY-MM-DD>\t<a> / <b>"; the skill appends one per joke it sends.
PAIRS_LOG = Path(__file__).resolve().parent / "pairs.log"
RESTING_DAYS = 182


def key(text):
    return re.sub(r"[^a-z]", "", text.lower())


def recently_used():
    if not PAIRS_LOG.exists():
        return set()
    cutoff = datetime.date.today() - datetime.timedelta(days=RESTING_DAYS)
    used = set()
    for line in PAIRS_LOG.read_text().splitlines():
        day, _, pair = line.partition("\t")
        try:
            fresh = datetime.date.fromisoformat(day.strip()) >= cutoff
        except ValueError:
            continue
        if fresh and " / " in pair:
            a, b = pair.split(" / ", 1)
            used.add(frozenset((key(a), key(b))))
    return used


def is_used(a, b, used):
    return frozenset((key(a), key(b))) in used


def phonemise(lines):
    if not lines:
        return []
    out = subprocess.run(
        ["espeak-ng", "-q", "-v", "en-gb", "-x", "--sep=_"],
        input="\n".join(lines) + "\n", capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    if len(out) != len(lines):
        sys.exit(f"espeak-ng returned {len(out)} lines for {len(lines)} inputs")
    return [tuple(t for t in line.replace(";", "").replace(" ", "_").split("_") if t) for line in out]


def plain(p):
    return tuple(t.translate(STRESS) for t in p)


def soft(p):
    out = []
    for t in p:
        bare = t.translate(STRESS)
        if bare in WEAK and not t.startswith(("'", ",")):
            bare = "@"
        out.append(bare)
    return tuple(out)


def load():
    if not CACHE.exists() or CACHE.stat().st_mtime < DICT.stat().st_mtime:
        words = sorted({w.split("/")[0] for w in DICT.read_text(errors="ignore").splitlines()[1:]
                        if w.split("/")[0].isalpha() and w.split("/")[0].islower()
                        and 2 <= len(w.split("/")[0]) <= 14} | set(EXTRA_WORDS))
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text("".join(f"{w}\t{' '.join(p)}\n" for w, p in zip(words, phonemise(words))))
    lexicon = []
    for w, p in (l.split("\t") for l in CACHE.read_text().splitlines()):
        toks = tuple(p.split())
        if w in FUNCTION_WORDS:
            toks = plain(toks)
        lexicon.append((w, toks))
    return lexicon


def splits(q, index, max_words=3, longest=12):
    results = []

    def walk(i, acc):
        if i == len(q):
            if len(acc) > 1:
                results.append(" ".join(acc))
            return
        if len(acc) == max_words:
            return
        for j in range(min(len(q), i + longest), i, -1):
            for w in index.get(q[i:j], ()):
                walk(j, acc + [w])

    walk(0, [])
    return results


def inside(q, lexicon):
    n = len(q)
    if n < 3:
        return []
    return [w for w, p in lexicon if len(p) > n
            and any(plain(p)[i:i + n] == q for i in range(len(p) - n + 1))]


def load_phrases(phrases):
    words = [w for ph in phrases for w in ph.split()]
    toks = iter(phonemise(words))
    out = []
    for ph in phrases:
        seq, bounds = [], []
        for w in ph.split():
            t = next(toks)
            if w.lower() in FUNCTION_WORDS:
                t = plain(t)
            bounds.append((len(seq), len(seq) + len(t)))
            seq.extend(soft(t))
        out.append((ph.split(), tuple(seq), bounds))
    return out


def in_phrases(term, q, phrases):
    n = len(q)
    hits = []
    for words, seq, bounds in phrases:
        if n < 2 or term.lower() in (w.lower() for w in words):
            continue
        for i in range(len(seq) - n + 1):
            if seq[i:i + n] != q:
                continue
            a = next(k for k, (s, e) in enumerate(bounds) if s <= i < e)
            b = next(k for k, (s, e) in enumerate(bounds) if s < i + n <= e)
            if bounds[a][0] == i and bounds[b][1] == i + n:
                swapped = term
            else:
                swapped = f"[{' '.join(words[a:b + 1])} ~ {term}]"
            hits.append(" ".join(words[:a] + [swapped] + words[b + 1:]))
    return hits


def random_links(lexicon, exact, softened, n, used):
    groups = [sorted(ws) for ws in exact.values() if len(ws) > 1 and all(3 <= len(w) <= 9 for w in ws)
              and not any(is_used(a, b, used) for a in ws for b in ws if a < b)]
    links = [f"same   {' / '.join(g)}" for g in random.sample(groups, min(n // 2, len(groups)))]
    pool = [(w, p) for w, p in lexicon if 4 <= len(w) <= 9]
    random.shuffle(pool)
    for w, p in pool:
        if len(links) >= n:
            break
        alts = [a for a in splits(soft(p), softened, max_words=2)
                if a.replace(" ", "") != w and all(len(x) > 2 for x in a.split())
                and not is_used(w, a, used)]
        if alts:
            links.append(f"split  {w} / {alts[0]}")
    random.shuffle(links)
    return links


def phrase_links(phrases, softened, used, per_phrase=6):
    for words, seq, bounds in phrases:
        found = []
        for a in range(len(words)):
            for b in range(a, min(a + 3, len(words))):
                span = seq[bounds[a][0]:bounds[b][1]]
                here = ["".join(c for c in w.lower() if c.isalpha()) for w in words[a:b + 1]]
                if len(span) < 2 or all(w in FUNCTION_WORDS for w in here):
                    continue
                alts = set(softened.get(span, ())) | set(splits(span, softened, max_words=2))
                for alt in alts - {" ".join(here), "".join(here)}:
                    new = [x for x in alt.split() if x not in here]
                    old = [x for x in here if x not in alt.split()]
                    if (alt.split() != here and new and all(len(x) > 2 for x in new)
                            and not is_used(" ".join(old), " ".join(new), used)):
                        found.append(" ".join(words[:a] + [alt] + words[b + 1:]))
        yield " ".join(words), sorted(set(found), key=len)[:per_phrase]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("terms", nargs="*", help="words or quoted phrases")
    ap.add_argument("--random", type=int, metavar="N",
                    help="print N random sound-alike links from the whole dictionary, and every link "
                         "hiding in the --phrase phrases, instead of looking up terms")
    ap.add_argument("-p", "--phrase", action="append", default=[],
                    help="a familiar phrase to hunt the inputs' sounds in (repeatable)")
    ap.add_argument("-n", type=int, default=12, help="max results per kind (default 12)")
    args = ap.parse_args()

    lexicon = load()
    exact, softened = defaultdict(set), defaultdict(set)
    for w, p in lexicon:
        exact[plain(p)].add(w)
        softened[soft(p)].add(w)

    phrases = load_phrases(args.phrase)
    used = recently_used()
    if args.random:
        print("== random links")
        for link in random_links(lexicon, exact, softened, args.random, used):
            print(f"  {link}")
        for phrase, hits in phrase_links(phrases, softened, used):
            if hits:
                print(f"== {phrase}\n  phrase {', '.join(hits)}")
        return
    if not args.terms:
        ap.error("give some terms, or --random N")
    for term, q in zip(args.terms, phonemise(args.terms)):
        own = {term.lower(), term.lower().replace(" ", "")}
        fresh = lambda ws: [w for w in ws if w not in own and not is_used(term, w, used)]
        by_len = lambda ws: sorted(fresh(ws), key=lambda w: (len(w), w))[:args.n]
        same = exact.get(plain(q), set())
        print(f"== {term}  [{' '.join(plain(q))}]")
        for kind, hits in (
            ("same", by_len(same)),
            ("close", by_len(softened.get(soft(q), set()) - same)),
            ("split", sorted(set(fresh(set(splits(plain(q), exact)) | set(splits(soft(q), softened)))),
                             key=lambda s: (s.count(" "), len(s)))[:args.n]),
            ("inside", by_len(inside(plain(q), lexicon))),
            ("phrase", list(dict.fromkeys(in_phrases(term, soft(q), phrases)))[:args.n]),
        ):
            if hits:
                print(f"  {kind:6} {', '.join(hits)}")


if __name__ == "__main__":
    main()
