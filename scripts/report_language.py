"""Translate generated labels only. Never rewrite names, identifiers or source text."""
import re

from language import english_label

LABELS = {
    '相邻轮次':'adjacent stage', '待补证':'Missing', '基础':'Basic',
    '中等':'Moderate', '较充分':'Substantial',
    '触发排除条件': 'Excluded by a hard constraint',
    '请核实是否存在直接竞争关系': 'Check for direct competition',
    '内部确认缺失或已过期': 'Missing or expired internal review',
    '核实机构主体、策略原文及核验时间': 'Verify investor identity, mandate and review date',
    '单家出资目标与已披露区间不符': 'Requested check size outside the disclosed range',
    '金额区间吻合': 'Check size within the disclosed range',
    '确认单家出资区间和币种': 'Confirm check size and currency',
    '所投项目存在直接竞争线索，需复核': 'Review potential competition with a portfolio company',
    '项目排除名单': 'Excluded by the founder',
    '同类交易':'Comparable product', '上下游线索':'Value chain', '场景相近':'Similar use case',
    '行业相关':'Related sector', '拓展线索':'Exploratory lead', '仅有公开偏好':'Public mandate only',
    '交易日':'Transaction date', '披露日代替':'Disclosure date proxy', '未披露':'Undisclosed',
    '活跃':'activity', '行业':'sector', '同阶段':'stage', '同城':'city',
    '同行业同阶段':'sector and stage', '半年内':'last 180 days',
    '产品':'product', '产业链':'value_chain', '场景':'application', '客户':'customer',
    '上下游':'value chain link', '应用场景':'application', '客户类型':'customer type',
    '领投经历':'lead experience', '近期出手':'recency',
    '缺少正文核验或有效原文':'Unverified article or invalid source',
    '缺少披露日或晚于截止日':'Missing publication date or published after cutoff',
    '空主体或本企业':'Missing company or target itself', '窗口外交易':'Outside the time window',
    '没有核实的直接投资方':'No verified direct investor',
    '竞争关系或硬条件需复核':'Review conflicts and hard constraints',
    '单笔金额超出披露范围':'Check size outside the disclosed range',
    '拓展线索，行业待核':'Exploratory lead, verify sector',
    '机器人传动与整机':'Robot actuation and assembly', '车载感知与集成':'Automotive sensing and integration',
    '锂电材料与电芯':'Battery materials and cells', '体外诊断与样本处理':'IVD and sample preparation',
    '半导体制造与设备':'Semiconductor manufacturing and equipment',
    '光通信器件与系统':'Optical components and systems', '卫星部件与整星':'Satellite parts and systems',
    '工业检测与工艺设备':'Industrial inspection and equipment',
}


def use_english(code, text):
    if code:
        return not code.lower().startswith('zh')
    return not re.search(r'[\u3400-\u9fff]',text)


def label(value):
    if value.startswith('加分·'):
        return 'bonus: ' + label(value[3:])
    if value.startswith('未计入直接投资：'):
        return 'Not a direct investment: ' + value.partition('：')[2]
    if '（被投项目在' in value:
        sector, _, side = value.partition('（被投项目在')
        return label(sector) + (' (upstream)' if side == '上游）' else ' (downstream)')
    return LABELS.get(value) or english_label(value)


def localize(data, project):
    if not use_english(project.get('language'), project.get('description','')):
        return data

    def render(x, field=''):
        if isinstance(x, list):
            return [render(row,field) for row in x]
        if isinstance(x, dict):
            if field in ('points','counts','bonus_detail'):
                return {label(k):v for k,v in x.items()}
            if field in ('dims','overlap'):
                return {label(k):[english_label(t) for t in v] for k,v in x.items()}
            if field == 'investors':
                return {name:render(proof) for name,proof in x.items()}
            if field in ('aliases','commercial'):
                return x
            return {k:render(v,k) for k,v in x.items()}
        if isinstance(x,str) and field in ('basis','check','reason','role','date_basis','level',
                                            'tags','products','stage','sectors','chain'):
            return label(x)
        return x
    return render(data)
