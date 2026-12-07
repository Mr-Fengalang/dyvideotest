import re, sys
from pypdf import PdfReader

garbled_pages = [ (p.extract_text() or '') for p in PdfReader('D:/dsh/dy/jiang2002_cn.pdf').pages ]
full = "\n".join(garbled_pages)

true_abs = ("The purpose of this study was to determine the changes in sex hormone level in men after ejaculation. "
"The serum testosterone concentrations of 28 male volunteers were investigated daily during abstinence period after ejaculation. "
"We found that fluctuations of testosterone levels from day 2 to day 5 of abstinence were minimal. On day 7 of abstinence, "
"a peak of serum testosterone appeared, reaching 145.7% of the baseline (P<0.01). After the peak, no regular fluctuation was observed. "
"Ejaculation was the premise and beginning of the 7 days' periodic phenomenon. If there was no ejaculation, there was no periodic changes "
"in serum testosterone level. These results indicate that the periodic change in serum testosterone level is caused by ejaculation.")

# locate garbled abstract: starts after 'Abstract' marker -> find the garbled line beginning with '97"'
i = full.find('97" ,61,02"')
seg = full[i:i+len(true_abs)+80]

def nospace(s): return [c for c in s if c not in ' \n\t']
g, t = nospace(seg), nospace(true_abs)
m = {}
conf = []
for a,b in zip(g,t):
    if a in m and m[a]!=b:
        conf.append((a,m[a],b))
    m.setdefault(a,b)
print("aligned", len(g), "mapsize", len(m), "conflicts", conf[:20])
out = full
for k,v in m.items():
    out = out.replace(k, v.upper() if False else v)
# print pages 1-2 (materials & methods / results) decoded
print("=========== DECODED ===========")
print(out[:6000])
