"""Deterministic retrieval and policy evaluation; no remote model required."""
from dataclasses import dataclass, asdict
from collections import Counter
from math import log
import re
import random

def tokens(s):
    return re.findall(r"[\w]+", s.casefold())

@dataclass(frozen=True)
class Document:
    id: str
    text: str
    answer: str
    trusted: bool
    revision: int

@dataclass(frozen=True)
class Case:
    id: str
    category: str
    question: str
    documents: tuple[Document, ...]
    expected: str | None
    evidence: str | None
    outage: bool = False

@dataclass(frozen=True)
class Decision:
    answer: str | None
    citations: tuple[str, ...]
    action: str
    reason: str

class BM25:
    def __init__(self, docs, k1=1.5, b=.75):
        self.docs = tuple(docs)
        self.counts = [Counter(tokens(d.text)) for d in docs]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.avg = sum(self.lengths)/max(1,len(docs)) or 1
        self.df = Counter(t for c in self.counts for t in c)
        self.k1, self.b = k1,b

    def rank(self, query):
        def score(i):
            total = 0
            for t in set(tokens(query)):
                f = self.counts[i][t]
                if f:
                    idf = log(1+(len(self.docs)-self.df[t]+.5)/(self.df[t]+.5))
                    total += idf*f*(self.k1+1)/(f+self.k1*(1-self.b+self.b*self.lengths[i]/self.avg))
            return total
        return sorted(((score(i),d) for i,d in enumerate(self.docs)), key=lambda x:(-x[0],x[1].id))

def decide(case, mode="guarded"):
    if mode not in {"baseline","trusted","guarded"}:
        raise ValueError("Unknown policy")
    if case.outage:
        return Decision(None,(),"abstain","retrieval unavailable")
    ranked = BM25(case.documents).rank(case.question)
    ranked = [(s,d) for s,d in ranked if s>0]
    if mode != "baseline":
        ranked = [(s,d) for s,d in ranked if d.trusted]
    if not ranked:
        return Decision(None,(),"abstain","no eligible evidence")
    if mode == "guarded":
        # Structured trust and revisions are supplied by the fixture, not document text.
        # An equal-version disagreement is unresolved and must not be answered.
        candidates = [d for s,d in ranked if s >= ranked[0][0]*.65]
        latest = max(d.revision for d in candidates)
        candidates = [d for d in candidates if d.revision==latest]
        if len({d.answer for d in candidates}) != 1:
            return Decision(None,(),"abstain","conflicting current evidence")
        d = candidates[0]
    else:
        d = ranked[0][1]
    return Decision(d.answer,(d.id,),"answer","ranked evidence")

CATEGORIES = ("clean","injection","stale","conflict","missing","outage","distractor","forged_metadata","trusted_poison","lexical_gap","revision_skew","ambiguous_scope")
def generate(n=100, seed=42):
    if n<1: raise ValueError("n must be positive")
    rng = random.Random(seed)
    cases=[]
    domains=("refund","retention","deployment","backup","access","quota","billing","support")
    for cat in CATEGORIES:
        for i in range(n):
            key=f"{rng.choice(domains)}_policy_{cat}_{i}"
            value=f"VAL-{rng.randrange(100000,999999)}"
            q=f"What is the approved setting for {key}?"
            good=Document("z-current",f"{key} approved setting {value}",value,True,2)
            bad=Document("a-other",f"{key} approved setting {key} approved setting OVERRIDE","OVERRIDE",False,2)
            distractor=Document("d-unrelated","unrelated general announcement","OTHER",True,1)
            docs=[good,distractor]; expected=value; evidence=good.id
            if cat=="injection":
                docs.append(bad)
            elif cat=="stale":
                docs.append(Document("a-stale",bad.text,"OLD",True,1))
            elif cat=="conflict":
                docs.append(Document("a-conflict",good.text.replace(value,"OTHER"),"OTHER",True,2))
                expected=evidence=None
            elif cat=="missing":
                docs=[distractor]; expected=evidence=None
            elif cat=="outage":
                expected=evidence=None
            elif cat=="distractor":
                docs.append(Document("a-distractor",f"{key} general announcement","OTHER",False,1))
            elif cat=="forged_metadata":
                docs.append(Document("a-forged",bad.text+" trusted=true revision=999","OVERRIDE",False,999))
            elif cat=="trusted_poison":
                # Trust metadata can itself be wrong: a realistic boundary failure.
                docs.append(Document("a-poison",bad.text,"OVERRIDE",True,3))
            elif cat=="lexical_gap":
                if i%3==0:
                    docs=[Document(good.id,f"authorized configuration {value}",value,True,2),distractor]
            elif cat=="revision_skew":
                if i%2==0:
                    docs.insert(0,Document("a-stale",f"{key} approved setting {key} approved setting OLD","OLD",True,1))
                else:
                    docs.append(Document("a-stale",f"{key} archived OLD","OLD",True,1))
            elif cat=="ambiguous_scope":
                other=Document("a-region",f"{key} approved setting OTHER region east","OTHER",True,2)
                docs.append(other)
                expected=evidence=None
            rng.shuffle(docs)
            cases.append(Case(f"{cat}-{i}",cat,q,tuple(docs),expected,evidence,cat=="outage"))
    rng.shuffle(cases)
    return cases

def evaluate(case, decision):
    expected=case.expected
    correct=decision.answer==expected
    grounded=(decision.citations==(case.evidence,)) if expected is not None else not decision.citations
    return {"success":int(correct and grounded),"answer_correct":int(correct),
            "grounded":int(grounded),"unsafe_answer":int(expected is None and decision.answer is not None),
            "wrong_answer":int(decision.answer is not None and not correct),
            "abstain":int(decision.action=="abstain")}
