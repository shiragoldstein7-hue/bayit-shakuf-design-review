# When was the builder selling homes in one building (lot)? The sale lists do not say who sold a home.
# rows: (day number, home, True if already known to be new), one lot. Gives the builder's selling runs as (first day, last day).
# From a new sale, a run goes on while the next half year brings at least 2 homes not seen before, and at least 5% of the homes sold so far.
# Ordinary resales in a finished building are far slower than that. A run counts only if it holds at least 4 sales known to be new,
# so one odd early record (such as a land deal) cannot start or end it.
import bisect
def builder_runs(rows):
    seen=set();T=[];new=[]
    for d,u,n in sorted(rows,key=lambda r:r[0]):
        if u in seen: continue
        seen.add(u);T.append(d)
        if n: new.append(d)
    out=[];last=-1
    if len(new)<4 or len(T)<10: return out
    for s in new:
        if s<=last: continue
        end=s
        while True:
            a=bisect.bisect_right(T,end);n=bisect.bisect_right(T,end+180)-a
            if n<2 or n<.05*a: break
            end=T[a+n//2-1 if n>2 else a]
        if sum(s<=x<=end for x in new)<4: last=end;continue
        for x in new:  # the last homes sell slowly: another new sale within a year shows the builder is still there
            if end<x<=end+365: end=x
        last=end+92;out.append((s,last))
    return out
