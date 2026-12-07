"""Minimal parser for WoW SavedVariables files (Lua table literals) -> Python dicts."""
import re
TOK=re.compile(r'\s*(?:--\[\[.*?\]\]|--[^\n]*)|\s*("(?:[^"\\]|\\.)*"|\[\[.*?\]\]|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?|[A-Za-z_][A-Za-z0-9_]*|\[|\]|\{|\}|=|,|;)',re.S)
def tokens(s):
    pos=0;n=len(s)
    while pos<n:
        m=TOK.match(s,pos)
        if not m:
            if s[pos:].strip()=='': return
            raise SyntaxError(s[pos:pos+50])
        pos=m.end()
        if m.group(1) is not None: yield m.group(1)
def unq(t):
    if t.startswith('[['): return t[2:-2]
    return bytes(t[1:-1],'utf-8').decode('unicode_escape').encode('latin-1').decode('utf-8','replace')
def parse(s):
    it=tokens(s);buf=[]
    def nxt(): return buf.pop() if buf else next(it,None)
    def peek():
        if not buf: buf.append(next(it,None))
        return buf[-1]
    def val():
        t=nxt()
        if t=='{': return table()
        if t.startswith('"') or t.startswith('[['): return unq(t)
        if t=='true': return True
        if t=='false': return False
        if t=='nil': return None
        try: return int(t)
        except ValueError: return float(t)
    def table():
        d={};i=1
        while True:
            t=peek()
            if t=='}': nxt();break
            if t in (',',';'): nxt();continue
            if t=='[':
                nxt();k=val();nxt();nxt();d[k]=val()
            else:
                t2=nxt()
                if re.match(r'[A-Za-z_]',t2) and peek()=='=' and t2 not in('true','false','nil'):
                    nxt();d[t2]=val()
                else:
                    buf.append(t2); d[i]=val(); i+=1
        return d
    out={}
    while True:
        t=nxt()
        if t is None: break
        if t in(',',';'): continue
        if peek()=='=': nxt(); out[t]=val()
    return out
