"""English aliases for the scorer's existing labels. Keep custom terms intact."""
import re
import unicodedata


# The first spelling is used for display. Sectors and product terms have
# separate vocabularies, e.g. "software" belongs to a broader sector.
SECTORS = {
    "机器人": "Robotics|robots|robot",
    "医疗": "Healthcare|health care|medical|medtech|medical devices|healthtech",
    "生物医药": "Biopharma|biotechnology|biotech|pharmaceuticals|biopharmaceuticals",
    "半导体": "Semiconductors|semiconductor|chips",
    "光电": "Optoelectronics|photonics|optics",
    "空天": "Aerospace|space tech|aviation",
    "交通": "Transportation|mobility|automotive|transport",
    "能源": "Energy|energy storage|renewable energy",
    "材料": "Materials|advanced materials|new materials",
    "人工智能": "Artificial intelligence|AI|machine learning",
    "工业": "Industrial|industrials|industry|manufacturing|industrial automation",
    "软件与信息": "Software & IT|software and IT|software|IT|information technology|SaaS|software and information technology",
    "消费与服务": "Consumer & services|consumer and services|consumer|consumer services",
    "农业环保": "Agriculture & environment|agriculture and environment|agriculture|environment",
}
DIMENSIONS = {
    "产品": "Product|products|product type|product types",
    "产业链": "Value chain|value chains|supply chain|supply chains|chain|value chain position",
    "场景": "Application|applications|scenario|scenarios|use case|use cases|application scenario|application scenarios",
    "客户": "Customer|customers|customer type|customer types|customer segment|customer segments|client|clients",
}
ROLES = {
    "领投": "Lead|led|lead investor",
    "联合领投": "Co-lead|co-led|colead|coled|co-lead investor|joint lead",
    "跟投": "Follower|follow|followed|following investor",
    "参投": "Participant|participated|participation|participating investor|co-investor",
    "追投": "Follow-on|follow on investment|followon|reinvestment|existing investor reinvestment",
    "独投": "Sole|sole investor|sole investment",
    "战略投资": "Strategic|strategic investor|strategic investment",
    "未披露": "Undisclosed",
    "FA": "FA|financial advisor|financial adviser|advisor|adviser",
    "LP": "LP|limited partner",
}
STAGES = {
    "种子前": "Pre-seed", "种子": "Seed", "天使": "Angel", "PREIPO": "Pre-IPO",
    "多阶段": "Multiple stages", "战略": "Strategic", "债权或混合": "Debt or hybrid",
    **{stage: "Series " + stage for stage in "ABCDEFGH"},
    **{"PRE" + stage: "Pre-" + stage for stage in "ABCDEFGH"},
}
TERMS = {
    "仿真": "Simulation|simulator|simulators|simulations",
    "测试工具": "Testing tools|testing tool|test tools|test tool|testing software|test software",
    "机器人仿真": "Robot simulation|robotics simulation|robotic simulation",
    "机器人评测": "Robot evaluation|robotics evaluation|robot testing|robot benchmarking|robotics benchmarking",
    "工业自动化": "Industrial automation|factory automation",
    "工业机器人厂商": "Industrial robot manufacturers|industrial robot manufacturer|industrial robot OEMs|industrial robot OEM|industrial robotics manufacturers",
    "工业机器人": "Industrial robots|industrial robot", "家庭机器人": "Home robots|household robots",
    "焊接机器人": "Welding robots|welding robot", "双臂机器人": "Dual-arm robots|dual-arm robot",
    "执行器": "Actuators|actuator", "丝杠": "Lead screws|lead screw", "伺服电机": "Servo motors|servo motor",
    "运动控制": "Motion control", "遥操作": "Teleoperation", "三维几何引擎": "3D geometry engine",
    "仿真数据": "Simulation data|simulated data", "训练数据": "Training data",
    "世界模型": "World models|world model", "通行模型": "Traversability models|traversability model",
    "传动": "Transmission", "家庭": "Home", "工业设计": "Industrial design",
    "芯片": "Chips|chip", "机器人": "Robots|robot|robotics", "医疗器械": "Medical devices|medical device",
    "传感器": "Sensors|sensor", "药物": "Drugs|drug", "疫苗": "Vaccines|vaccine", "抗体": "Antibodies|antibody",
    "检测设备": "Inspection equipment|test equipment", "电池": "Batteries|battery",
    "激光器": "Lasers|laser", "电机": "Motors|motor", "无人机": "Drones|drone", "卫星": "Satellites|satellite",
    "大模型": "Foundation models|foundation model|large language models|large language model|LLM|LLMs",
    "软件": "Software", "平台": "Platform|platforms", "智能体": "AI agents|AI agent",
    "光模块": "Optical modules|optical module", "材料": "Materials|material", "试剂": "Reagents|reagent",
    "手术系统": "Surgical systems|surgical system", "成像": "Imaging", "控制器": "Controllers|controller",
    "显示屏": "Displays|display", "滤波器": "Filters|filter", "数据库": "Databases|database",
    "电源": "Power supplies|power supply", "显微镜": "Microscopes|microscope",
    "原料": "Raw materials|raw material", "零部件": "Components|component|parts",
    "设备": "Equipment|machinery", "整机": "Complete systems|complete system|finished products|end products",
    "服务": "Services|service", "系统": "Systems|system", "检测": "Testing|inspection",
    "数据": "Data", "算法": "Algorithms|algorithm", "通信": "Communications|telecommunications",
    "手术": "Surgery|surgical", "诊断": "Diagnostics|diagnosis|diagnostic", "筛查": "Screening",
    "康复": "Rehabilitation", "物流": "Logistics", "仓储": "Warehousing",
    "质检": "Quality inspection|quality control", "自动驾驶": "Autonomous driving|self driving",
    "储能": "Energy storage", "发电": "Power generation", "充电": "Charging", "农业": "Agriculture",
    "教育": "Education", "消费": "Consumer", "数据中心": "Data centers|data center|data centres|data centre",
    "肿瘤": "Oncology|cancer", "眼科": "Ophthalmology", "口腔": "Dentistry|dental",
    "骨科": "Orthopedics|orthopaedics", "心血管": "Cardiovascular", "零售": "Retail",
    "航空": "Aviation", "航天": "Spaceflight", "安防": "Security", "办公": "Office",
    "制造": "Manufacturing", "算力": "Compute", "推理": "Inference", "训练": "Training",
    "焊接": "Welding", "巡检": "Site inspection", "配送": "Delivery", "电商": "E-commerce|ecommerce",
    "临床检验": "Clinical testing|clinical diagnostics", "药品流通": "Drug distribution",
    "病历管理": "Medical records management", "机器人操作": "Robot manipulation|robotic manipulation",
    "生产焊接": "Production welding", "生物制药": "Biopharmaceutical manufacturing",
    "卫星平台": "Satellite platforms|satellite platform", "物流分拣": "Logistics sorting",
    "影像检查": "Medical imaging", "激光雷达": "LiDAR",
    "医院": "Hospitals|hospital", "工业": "Industrial|industrial customers|manufacturers",
    "药企": "Pharmaceutical companies|pharma companies", "车企": "Automakers|automotive OEMs",
    "个人": "Individuals|consumers", "机构": "Institutions", "企业": "Enterprises|enterprise",
    "上游": "Upstream", "下游": "Downstream",
}


def _key(text):
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"[\s_‐‑–—-]+", " ", text.strip().casefold())


def _aliases(table):
    return {_key(alias): label for label, names in table.items() for alias in names.split("|")}


_SECTOR = _aliases(SECTORS)
_DIMENSION = _aliases(DIMENSIONS)
_TERM = _aliases(TERMS)
_ROLE = _aliases(ROLES)
_DISPLAY = {label: names.split("|")[0] for table in (TERMS, SECTORS, DIMENSIONS, ROLES, STAGES)
            for label, names in table.items()}


def english_label(label):
    if label.endswith("轮"):
        stage = label[:-1]
        if stage in STAGES:
            return STAGES[stage]
        series = re.fullmatch(r"(?i)(pre[- ]?)?([a-h])(\d*\+*)", stage)
        if series:
            prefix = "Pre-" if series[1] else "Series "
            return prefix + series[2].upper() + series[3]
    return _DISPLAY.get(label, label)


def normalize_role(role):
    return _ROLE.get(_key(role), role.strip())


def _values(values, aliases):
    return sorted({aliases.get(_key(v), v.strip()) for v in values if v.strip()})


def normalize_tags(tags):
    return _values(tags, _SECTOR)


def normalize_dims(dims):
    result = {}
    for key, values in dims.items():
        key = _DIMENSION.get(_key(key), key)
        result.setdefault(key, set()).update(_values(values, _TERM))
    return {key: sorted(values) for key, values in result.items()}


# Only business terms with an unambiguous signal are expanded in free text.
# Do not infer paying customers, investor roles or supplier relationships.
_HINTS = {
    "人工智能": r"ai|artificial intelligence|machine learning|deep learning|computer vision",
    "软件": r"software|saas", "平台": r"platforms?", "数据": r"data|databases?",
    "工业": r"industrial|industrials|factories|factory", "制造": r"manufacturing",
    "工业自动化": r"(?:industrial|factory) automation", "自动化": r"automation",
    "机器人": r"robots?|robotics?", "机械臂": r"robotic arms?", "具身智能": r"embodied (?:ai|intelligence)",
    "仿真": r"simulat(?:ion|or)s?", "测试工具": r"test(?:ing)? (?:tools?|software|platforms?)",
    "医疗": r"health ?care|medical|medtech|healthtech", "医院": r"hospitals?",
    "医疗器械": r"medical devices?", "手术": r"surgery|surgical", "诊断": r"diagnos(?:tics?|is)",
    "医学影像": r"medical imaging", "临床": r"clinical", "康复": r"rehabilitation",
    "生物医药": r"biotech(?:nology)?|biopharma(?:ceuticals?)?|pharma(?:ceuticals?)?",
    "肿瘤": r"oncology|cancer", "基因": r"gen(?:e|omics?)", "药物": r"drugs?",
    "半导体": r"semiconductors?", "芯片": r"chips?", "光电": r"photonics|optoelectronics",
    "航空": r"aviation|aerospace", "航天": r"spacecraft", "汽车": r"automotive|vehicles?|automobiles?",
    "能源": r"energy|renewables?", "储能": r"energy storage", "材料": r"materials?",
    "消费": r"consumer", "零售": r"retail", "农业": r"agriculture|agricultural|agtech",
    "环保": r"environmental protection|recycling", "物流": r"logistics",
    "组件": r"components?", "设备": r"equipment|machinery", "传感器": r"sensors?",
    "减速器": r"(?:gear|speed|harmonic) reducers?|harmonic drives?",
    "关节模组": r"joint modules?", "灵巧手": r"dexterous hands?",
    "机器人本体": r"robot bodies|robot body|complete (?:humanoid )?robots?|(?:builds?|develops?|manufactures?) humanoid robots?",
    "自动驾驶": r"autonomous driving|self driving", "激光雷达": r"lidar",
    "激光雷达芯片": r"lidar chips?", "激光雷达模组": r"lidar modules?", "驾驶辅助系统": r"adas",
    "电池": r"batter(?:y|ies)", "电解质": r"electrolytes?", "正极材料": r"cathode materials?",
    "电池整包": r"battery packs?", "电芯制造": r"cell manufacturing|manufactures? battery cells",
    "体外诊断": r"in vitro diagnostics?|ivd", "诊断试剂": r"diagnostic reagents?|test kits?",
    "样本前处理": r"sample prep(?:aration)?", "诊断仪器": r"diagnostic instruments?",
    "晶圆": r"wafers?", "光刻胶": r"photoresists?", "刻蚀设备": r"etch(?:ing)? equipment",
    "晶圆代工": r"(?:wafer|semiconductor) (?:fabs?|foundry|foundries)|wafer fabrication",
    "数据中心": r"data cent(?:er|re)s?", "光通信": r"optical communications?",
    "光芯片": r"photonic chips?", "激光器": r"lasers?", "光通信系统": r"optical communication systems?",
    "卫星": r"satellites?", "星敏感器": r"star trackers?", "反作用飞轮": r"reaction wheels?",
    "卫星平台": r"satellite platforms?", "卫星星座": r"satellite constellations?",
    "焊接": r"weld(?:ing|s)?", "视觉检测": r"visual inspection", "质检": r"quality (?:inspection|control)",
    "焊接设备": r"welding equipment", "焊接机器人": r"welding robots?",
}
_PATTERNS = [(term, re.compile(r"\b(?:" + pattern + r")\b")) for term, pattern in _HINTS.items()]


def business_terms(text):
    if not re.search("[a-zA-Z]", text):
        return text
    words = _key(text)
    words = re.sub(r"\b(?:chat|trading|customer service) ?robots?\b", "software", words)
    terms = [term for term, pattern in _PATTERNS if pattern.search(words)]
    # The original Chinese matcher accepts AI before any letter, even in "aircraft".
    text = re.sub(r"(?<![a-z])ai(?=[a-z])", "", text, flags=re.I)
    return text + " " + " ".join(terms)
