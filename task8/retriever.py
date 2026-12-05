import re

from rank_bm25 import BM25Okapi


def split_words(text):
    text = text.lower()
    text = re.sub(r"cse(\d+)", r"cse\1 cse \1", text)
    return re.findall(r"[a-z0-9]+", text)


def load_clauses(path):
    clauses = []
    for clause in open(path).read().split("."):
        clause = clause.strip()
        if clause != "":
            clauses.append(clause + ".")
    return clauses


class Retriever:
    def __init__(self, path, k=8):
        self.clauses = load_clauses(path)
        self.k = k
        self.bm25 = BM25Okapi([split_words(c) for c in self.clauses])

    def get_context(self, question):
        rules = [c for c in self.clauses if ":-" in c]
        scores = self.bm25.get_scores(split_words(question))
        ranked = sorted(range(len(self.clauses)), key=lambda i: scores[i], reverse=True)
        facts = []
        for i in ranked:
            if len(facts) == self.k:
                break
            if scores[i] > 0 and ":-" not in self.clauses[i]:
                facts.append(self.clauses[i])
        return "\n".join(rules + facts)
