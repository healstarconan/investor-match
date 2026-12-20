"""Run the frozen historical ranking on verified, public inputs."""
import json
import sys
from pathlib import Path
import history
from signals import annotate

WEIGHTS = [1,3,2,0,5,1,2,1,2,1]
def discover(data):
    seen=set()
    rows=[]
    for r in data["history"]:
        if r["event"] in seen:
            raise ValueError("请先合并同轮报道和参投机构")
        seen.add(r["event"])
        if r.get("source","").startswith(("https://","http://")):
            rows.append(annotate(r))
    target=annotate(data["project"])
    matrix=history.features(rows,target)
    return {"profile":{k:target[k] for k in ("tags","stage","dims")},
            "candidates":[{"id":i,"score":sum(x*y for x,y in zip(matrix[i],WEIGHTS)),
                           "hits":dict(zip(["活跃","行业","阶段","城市","同行业同阶段","半年内",*history.DIMENSIONS],matrix[i]))}
                          for i in history.rank(matrix,WEIGHTS) if i not in data.get("blocked",[])]}

if __name__=="__main__":
    print(json.dumps(discover(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))),ensure_ascii=False,indent=2))
