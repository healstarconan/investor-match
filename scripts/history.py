"""Historical discovery only. Input rows are verified, de-duplicated company rounds."""
import hashlib
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date

TAGS = {
    '机器人':'机器人|具身|灵巧手|机械臂|人形|关节模组',
    '医疗':'医疗|器械|诊断|手术|医学|医院|健康|影像|医用|临床|康复|脊柱|口腔|诊所|筛查|内镜|心血管|骨科|眼科|疗法|治疗|患者|疾病',
    '生物医药':'生物|抗体|药|蛋白|基因|细胞|疫苗|菌株|核酸|核苷|小分子|肿瘤|靶向|酶|多肽',
    '半导体':'半导体|芯片|集成电路|晶圆|封装|光刻|掩模|晶体管|射频|滤波器|存储器|功率器件|电容|集成电子',
    '光电':'光电|光子|光通信|光学|红外|热成像|激光|光纤|光互连|光模块|显示屏|探测器',
    '空天':'航空|卫星|火箭|航天|无人机|低空|飞行|航天器|EVTOL',
    '交通':'汽车|驾驶|车载|底盘|智驾|交通|车型|单车|出行|自行车|电动车|无人车|悬架|物流|船舶',
    '能源':'电池|能源|光伏|储能|氢能|发电|电力|充电|油气|电网|聚变|风电|核能',
    '材料':'材料|高分子|合金|化学|涂层|金属|陶瓷|磁流体|复合膜|橡胶|纤维|石墨|树脂',
    '人工智能':'人工智能|(?<![a-z])AI|智能体|大模型|视觉|算法|机器学习|类脑|深度学习|推理|算力|智能计算|多模态|自然语言',
    '工业':'装备|工业|设备|制造|自动化|精密|传感|电机|机床|仪器|低温|工厂|高端仪|增材|3D打印|检测|控制器|执行器|泵|压缩机|工艺|零部件',
    '软件与信息':'数据|软件|平台|云计算|安全|数字化|数智|互联网|智慧|管理系统|通信|媒体|信息化|网络|虚拟现实|物联网|终端|数据库',
    '消费与服务':'零售|消费|品牌|床品|家用|运动|手办|宠物|啤酒|咖啡|饮品|护肤|食品|餐饮|教育|派对|游戏|文旅|电商|家居|娱乐|玩具|酒店|服装',
    '农业环保':'农业|养殖|农田|育种|作物|种植|水产|环保|污水|废水|回收|环境治理',
}
def tags(text):
    return {k for k,v in TAGS.items() if re.search(v,text or '',re.I)}

def stage(raw):
    text = re.sub(r'[\s_—-]', '', unicodedata.normalize('NFKC',raw or '').upper())
    labels = re.findall(r'PREIPO|种子|天使|(?:PRE)?[A-H](?![A-Z])',text)
    if len(set(labels))>1:
        return '多阶段'
    if labels:
        return labels[0]
    if '战略' in text:
        return '战略'
    if '债' in text:
        return '债权或混合'
    return ''

def features(history, target):
    group = defaultdict(list)
    end = date.fromisoformat(target['date'])
    for r in history:
        age = (end-date.fromisoformat(r['date'])).days
        if not 0<age<=730 or r['published']>=target['date'] or r['company_id']==target['company_id']:
            continue
        for i in set(r['investors']):
            group[i].append(r)
    result = {}
    for i, rows in group.items():
        counts = Counter()
        for r in rows:
            shared = set(r['tags']).intersection(target['tags'])
            sector = bool(shared)
            equal = r['stage']==target['stage'] and r['stage'] not in ('','多阶段','债权或混合')
            local = bool(r['city'] and r['city']==target['city'])
            recent = (end-date.fromisoformat(r['date'])).days<=180
            overlap = [bool(set(target['dims'][k]).intersection(r['dims'][k])) for k in DIMENSIONS]
            counts.update(dict(zip(DIMENSIONS,overlap)))
            counts.update(dict(activity=1,sector=sector,stage=equal,local=local,
                               similar=sector and equal, recent=recent))
        result[i] = tuple(counts[k] for k in ('activity','sector','stage','local','similar','recent',*DIMENSIONS))
    return result

def rank(matrix,weights):
    def order(i):
        return -sum(a*b for a,b in zip(matrix[i],weights)),hashlib.sha256(i.encode()).digest()
    return sorted(matrix,key=order)

DIMENSIONS = {
    "产品": "芯片|机器人|医疗器械|传感器|药物|疫苗|抗体|检测设备|电池|激光器|电机|无人机|卫星|大模型|软件|平台|智能体|光模块|材料|试剂|手术系统|成像|控制器|显示屏|滤波器|仿真|数据库|电源|显微镜",
    "产业链": "原料:原料|材料|前驱体;零部件:组件|元件|部件|芯片|模块|模组|传感器|轴承;设备:设备|仪器|机床|装备;整机:整机|整车|机器人|飞行器;软件:算法|软件|系统|平台;服务:检测服务|咨询|运营服务|技术服务|解决方案",
    "场景": "手术|诊断|筛查|康复|工业自动化|物流|仓储|质检|自动驾驶|储能|发电|充电|农业|教育|消费|数据中心|通信|肿瘤|眼科|口腔|骨科|心血管|零售|航空|航天|安防|办公|制造|算力|推理|训练|焊接|巡检|配送|仿真|电商",
    "客户": "医院:医院|诊所|医疗机构|医生;工业:工厂|制造商|制造企业|工业客户;药企:药企|药厂|制药企业;车企:车企|车厂|整车厂|汽车厂商;个人:个人用户|家庭|消费者|患者;机构:政府|园区|高校|科研院所|实验室;企业:企业客户|企业用户|品牌商|零售商|商家",
}
def dimensions(text):
    output={}
    for k,s in DIMENSIONS.items():
        if ':' in s:
            tokens=[a for a,b in (v.split(':') for v in s.split(';')) if re.search(b,text)]
        else:
            tokens=[v for v in s.split('|') if v in text]
        output[k]=tokens
    return output
