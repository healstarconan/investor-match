"""Positive signals from observable business activities, not inferred investor intent."""
import re
import unicodedata

import history
from language import business_terms, normalize_dims, normalize_tags

# Each link needs both a specific end market and complementary technical roles.
# The link establishes possible relevance, never a supplier/customer relationship.
LINKS = [
    ("机器人传动与整机",r"机器人|具身",r"减速器|关节模组|传动件|伺服电缸|谐波齿轮|灵巧手",r"整机(?!厂|商|企业|客户)|人形机器人本体|人形机器人研发|机器人本体"),
    ("车载感知与集成",r"车载|汽车|车规|乘用车|自动驾驶|智驾",r"激光雷达.*芯片|车规.*传感器|车载.*光源",r"激光雷达模组|整车控制|驾驶辅助系统|智驾系统|车载雷达系统"),
    ("锂电材料与电芯",r"锂电|电池|电芯",r"电解质|隔膜|锂盐|正极材料|负极材料",r"生产电芯|电芯制造|电池整包|动力电池系统"),
    ("体外诊断与样本处理",r"医院|检验科|体外诊断|临床|肿瘤",r"检测试剂|诊断试剂|试剂盒",r"样本前处理|样本.*分离|诊断仪器|免疫分析仪"),
    ("半导体制造与设备",r"晶圆|半导体|芯片",r"光刻胶|刻蚀设备|检测设备|离子注入机|光刻机",r"晶圆代工|晶圆制造|芯片制造|晶圆厂"),
    ("光通信器件与系统",r"光通信|数据中心|光互连",r"光芯片|激光器|光引擎",r"光模块制造|光模块集成|光通信系统"),
    ("卫星部件与整星",r"卫星|航天",r"反作用飞轮|星敏感器|星载芯片|姿态控制器",r"整星|卫星平台|卫星星座"),
    ("工业检测与工艺设备",r"焊接|焊缝|焊点",r"质检|视觉检测|缺陷检测",r"焊接设备|焊接机器人|焊接生产线"),
]
SCENES = {
    "临床检验":"检验科|体外诊断|临床检验|医学检验",
    "药品流通":"连锁药店|处方审核|药品追溯|药品批号",
    "病历管理":"病历|医院信息科",
    "机器人操作":"人形机器人|灵巧手|具身智能|机械臂",
    "生产焊接":"焊缝|焊接|焊点",
    "生物制药":"细胞疗法|细胞治疗|生物制药|无菌灌装|药品生产",
    "卫星平台":"卫星|整星",
    "物流分拣":"分拣|物流仓库|冷链仓储",
    "影像检查":"医学成像|眼底相机|磁共振|医学影像",
    "激光雷达":"激光雷达|激光测距",
}
GENERIC = {"材料","系统","软件","平台","设备","制造","检测","服务","数据","机器人","算法","通信"}

def normalize_stage(raw):
    text = unicodedata.normalize("NFKC",raw or "").upper()
    text = re.sub(r"[‐‑–—]", "-", text)
    text = re.sub(r"\bA\s+(?=PRE|SEED|SERIES|STRATEGIC|DEBT)", "", text)
    text = re.sub(r"(?<![A-Z])PRE[ _-]*(SEED|IPO)(?![A-Z])",r"PRE\1",text)
    text = re.sub(r"\bSERIES[ _-]*", "", text)
    text = re.sub(r"(?<![A-Z])PRE[ _-]+(?=[A-H](?![A-Z]))","PRE",text)
    labels = set(re.findall(r"(?<![A-Z])(?:PREIPO|PRESEED|SEED|ANGEL|(?:PRE)?[A-H])(?![A-Z])|天使|种子",text))
    labels = {{"SEED":"种子","ANGEL":"天使","PRESEED":"种子前"}.get(x,x) for x in labels}
    if "种子前" in text:
        labels.discard("种子")
        labels.add("种子前")
    if re.search(r"(?:[A-H][0-9+]*|ANGEL|SEED|天使|种子)(?:轮| ROUND)?(?:\s*(?:及|、|和|与|/|&|AND)\s*)(?:[A-H](?![A-Z])|ANGEL|SEED|天使|种子)",text):
        return "多阶段"
    if "多阶段" in text or re.search(r"\b(?:MULTI|MULTIPLE)[ -]?STAGES?\b", text):
        return "多阶段"
    if len(labels)>1:
        return "多阶段"
    if labels:
        return labels.pop()
    if "战略" in text or re.search(r"\bSTRATEGIC\b", text):
        return "战略"
    return "债权或混合" if "债" in text or re.search(r"\b(?:DEBT|HYBRID)\b", text) else ""

def annotate(row):
    text = row.get("description") or ""
    text = re.sub(r"[^，。；]*(?:团队来自|曾任职|曾就职|毕业于|此前供职)[^，。；]*","",text)
    text = re.sub(r"(交易|客服|聊天|炒股)机器人","软件",text)
    text = business_terms(text)
    dims = history.dimensions(text)
    if "测试工具" in text:
        dims["产品"].append("测试工具")
    supplied = normalize_dims(row.get("dims",{}))
    # An institution mentioned in a bio or a pilot is not a paying customer.
    dims["客户"] = []
    for k in history.DIMENSIONS:
        if k in supplied:
            dims[k]=supplied[k]
    if "场景" not in supplied:
        dims["场景"]=sorted(set(dims["场景"]) | {k for k,v in SCENES.items() if re.search(v,text)})
    links={}
    for label,market,up,down in LINKS:
        if re.search(market,text):
            a,b=bool(re.search(up,text)),bool(re.search(down,text))
            if a != b:
                links[label]="上游" if a else "下游"
    tags = normalize_tags(row["tags"]) if "tags" in row else sorted(history.tags(text))
    return dict(row,stage=normalize_stage(row.get("stage")),tags=tags,
                dims=dims,city=row.get("city",""),links=links)

def compare(a,b):
    common=sorted(set(a["tags"]) & set(b["tags"]))
    shared={}
    for key in history.DIMENSIONS:
        values=set(a["dims"][key]) & set(b["dims"][key])
        if key in ("产品","场景"):
            values-=GENERIC
        if values:
            shared[key]=sorted(values)
    links=[f"{k}（被投项目在{b['links'][k]}）" for k,v in a["links"].items()
           if k in b["links"] and b["links"][k]!=v]
    return common,shared,links
