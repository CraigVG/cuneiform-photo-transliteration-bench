"""Monotone line and sign alignment for ATF reading strings."""
import collections
import re
import unicodedata
from functools import lru_cache

GAP="§gap"
ONE="§one"
ABSTAIN="§abstain"
UNKNOWN={GAP,ONE}
NUM=re.compile(r"^(?:\d+(?:/\d+)?(?:\([^()]+\))?)$")
TRANS=str.maketrans(dict(zip("₀₁₂₃₄₅₆₇₈₉šṣṭḫĝŋ",[*"0123456789","sz","s,","t,","h","g~","g~"])))
SIDES=("obverse","reverse","unplaced")

@lru_cache(maxsize=16384)
def tokens(line,reference):
    s=unicodedata.normalize("NFC",line.lower()).translate(TRANS)
    # An explicit placeholder stays distinct from silence. Lost restorations cannot earn a match.
    s=re.sub(r"\{\{[^}]*\}\}|%(?:[a-z][\w/-]*)|\(\$.*?\$\)", " ",s)
    mask=" "+(GAP if reference else ABSTAIN)+" "
    # If only part of a sign is restored, the printed remainder is not another sign.
    s=re.sub(r"[^.\s{}:\-+&|\[\]]*\[[^\]]*\][^.\s{}:\-+&|\[\]]*|\.\.\.|…|<[^>]+>",mask,s)
    s=re.sub(r"[#?!*⸢⸣⸤⸥_°†]","",s)
    s=s.replace("×","x")
    pattern=r"\|[^|]+\||(?:\d+(?:/\d+)?|n)\([^()]+\)|[^.\s{}:\-+&();/]+"
    out=[]
    for token in re.findall(pattern,s):
        if token in {"x","[","]"}:token=ONE if reference else ABSTAIN
        if token==GAP and out and out[-1]==GAP:continue
        out.append(token)
    return tuple(out)

def known(a):
    return sum(x not in UNKNOWN for x in a)

def grams(tokens_):
    return {p for p in zip(tokens_,tokens_[1:]) if not any(x in UNKNOWN|{ABSTAIN} for x in p) and not all(NUM.fullmatch(x) for x in p)}

def index(references):
    df=collections.Counter()
    for ref in references:
        df.update(set(g for lines in ref.values() for line in lines for g in grams(tokens(line,True))))
    return df

def walk(ops,i,j):
    seq=[]
    while i or j:
        op=ops[i][j]
        seq.append((i-1 if op!="I" else None,j-1 if op!="D" else None,op))
        i-=op not in {"I","W"}
        j-=op!="D"
    return seq[::-1]

@lru_cache(maxsize=8192)
def sign_align(a,b):
    n,m=len(a),len(b)
    dp=[list(range(m+1))]+[[0]*(m+1) for _ in a]
    op=[["I"]*(m+1) for _ in range(n+1)]
    for i,x in enumerate(a,1):
        dp[i][0]=dp[i-1][0]+int(x not in UNKNOWN);op[i][0]="D"
        for j,y in enumerate(b,1):
            masked=x in UNKNOWN
            choices=[(dp[i-1][j-1]+int(not masked and x!=y),"M"),
                     (dp[i-1][j]+int(not masked),"D"),
                     (dp[i][j-1]+1,"I")]
            if x==GAP:choices.insert(1,(dp[i][j-1],"W"))
            dp[i][j],op[i][j]=min(choices,key=lambda v:v[0])
    return dp[n][m],walk(op,n,m)

def line_align(a,b):
    n,m=len(a),len(b)
    dp=[[0]*(m+1) for _ in range(n+1)]
    op=[["I"]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1):
        dp[i][0]=dp[i-1][0]+known(a[i-1]);op[i][0]="D"
    for j in range(1,m+1):dp[0][j]=dp[0][j-1]+len(b[j-1])
    for i,x in enumerate(a,1):
        for j,y in enumerate(b,1):
            dp[i][j],op[i][j]=min([(dp[i-1][j-1]+sign_align(x,y)[0],"M"),
                                    (dp[i-1][j]+known(x),"D"),
                                    (dp[i][j-1]+len(y),"I")],key=lambda v:v[0])
    return walk(op,n,m)

def score(ref,pred,df):
    counts=collections.Counter()
    if set(ref)=={"unplaced"}:
        pred={"unplaced":[s for face in SIDES for s in pred.get(face,[])]}
    for face in SIDES:
        a=[tokens(line,True) for line in ref.get(face,[])]
        b=[tokens(line,False) for line in pred.get(face,[])]
        for i,j,_ in line_align(a,b):
            x,y=a[i] if i is not None else (),b[j] if j is not None else ()
            edits,path=sign_align(x,y)
            denominator=known(x)
            counts.update(edits=edits,reference=denominator,lines=int(denominator>0),numerals=sum(bool(NUM.fullmatch(v)) for v in x),
                          damage_slots=sum(v in UNKNOWN for v in x),abstentions=y.count(ABSTAIN))
            hits=set()
            for k,l,_ in path:
                if k is not None and x[k] in UNKNOWN:
                    if l is not None and y[l]==ABSTAIN:hits.add(k)
                    continue
                counts["columns"]+=1
                if k is not None and l is not None and x[k]==y[l]:
                    counts["matched"]+=1
                    counts["numeral_matched"]+=bool(NUM.fullmatch(x[k]))
            counts["damage_abstained"]+=len(hits)
            if denominator:
                counts["line_ser_sum"]+=edits/denominator
                counts["usable"]+=any(df[g]<=5 for g in grams(x)&grams(y))
            elif i is None:counts["spurious_lines"]+=1
    return counts

def ratio(a,b):
    return a/b if b else None

def metrics(c):
    return dict(sign_accuracy=ratio(c["matched"],c["columns"]),line_ser=ratio(c["edits"],c["reference"]),
                mean_line_ser=ratio(c["line_ser_sum"],c["lines"]),numeral_accuracy=ratio(c["numeral_matched"],c["numerals"]),
                abstention_precision=ratio(c["damage_abstained"],c["abstentions"]),abstention_recall=ratio(c["damage_abstained"],c["damage_slots"]),
                searchable_lines=ratio(c["usable"],c["lines"]),
                **{k:c[k] for k in ("matched","columns","edits","reference","lines","numerals","numeral_matched","usable","abstentions","damage_slots","damage_abstained","spurious_lines")})
