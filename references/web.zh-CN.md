# 联网检索与评分

[English](web.md) | 简体中文

助手在技能目录外创建两个 UTF-8 文件，并使用宿主提供的联网搜索。评分脚本只用 Python 标准库，无需数据库或额外搜索密钥。以下示例均为虚构，脚本会拒绝示例网址。

## project.json

```json
{
  "description":"给工业机器人厂商提供仿真测试软件，已有两家付费客户",
  "language":"zh-CN","market":"United States","search_language":"en",
  "terms":["industrial robot simulation","virtual commissioning","robot testing software"],
  "city":"杭州","stage":"天使轮","currency":"CNY","round_total":10000000,
  "tags":["机器人","工业","软件与信息"],
  "dims":{"产品":["仿真","测试工具"],"产业链":["软件"],"场景":["机器人仿真","工业自动化"],"客户":["工业机器人厂商"]}
}
```

- **报告语言与检索市场分开设置。** `language` 可选 `en` 或 `zh-CN`，缺省时根据公司简介判断。项目位于杭州、希望接洽美国投资人时，可按上例用中文写报告、用英文检索。`city` 表示项目所在城市，`market` 用目标市场当地语言填写希望接洽的投资机构所在地区。项目所在城市不限制投资机构所在地。未指定市场时根据上下文选择起点，说明假设并保留适合的跨境投资机构。
- `search_language` 控制检索词后缀，可选 `en` 或 `zh-CN`。由助手提取适合目标市场的公开搜索词 `terms`，至少一个。其他语言的查询由助手继续翻译，结构化字段统一为英文或简体中文，报告回译成用户需要的语言。保留原文机构名、日期、金额单位及链接。
- 可选的 `public_peers` 和 `public_firms` 只用于生成检索词。只填已公开的同类企业和机构名称，不填项目方。两者均不加分。查看 `coverage_check` 中的样本集中度和轮次缺口，并逐条核对 `match_proof`。
- as_of 默认为本地当天（含当天），也可指定 YYYY-MM-DD。company_id 为目标公司代号，已知时要与报道中的 company 一致以排除自身。limit 默认 5。仅当用户明确单家目标或寻找领投时才填 ticket 或 seeking_lead。金额统一用币种基本单位。
- 检索关键词要脱敏，stage、market、city 等字段也可能出现在查询中。地区敏感时省略相关字段。项目和各案例共用 tags 和 dims 词表，未知维度用空数组。产品、产业链、场景、客户对应 product、value_chain、application、customer。脚本词表以外的专用标签应在两端采用相同写法。不要将机器人软件的客户误标为它的产品，不能凭产品用途推断付费客户。缺省标签按 scripts/signals.py 的关键词规则生成。
- blocked 数组列明确排除项。checks 以机构名为键，例如 `{"某机构":{"decision":"review","reason":"同名基金主体待核"}}`。明确限制用 block，潜在冲突用 conflict 为 true。ticket_range 是两个数字，与 currency 一起填写。机构是否有钱、现在是否愿投，不能从历史参与直接推断。
- aliases 可按品牌汇总已证实的别名或子品牌，例如 `{"披露名":{"brand":"统一品牌","source":"https://example.invalid/identity"}}`。身份不明不归并。相同品牌、策略不同的基金保持分开。

## articles.jsonl

每行一个 JSON 对象。verified 为 true 表示助手已读正文并确认日期、角色、名称和本轮参投关系，仍有主体歧义时必须在 checks 记为 review。不要复制整篇报道、私人联系方式或无关网页内容。

```jsonl
{"event":"甲-天使","company":"甲","stage":"天使轮","published":"2026-02-03","description":"工业机器人虚拟调试与测试软件","tags":["工业","机器人"],"dims":{"产品":["仿真"],"场景":["工业自动化"],"产业链":["软件"],"客户":[]},"investors":{"领投":["乙"],"参投":["丙"],"FA":["丁"]},"source":"https://example.invalid/news","verified":true}
{"mandate":"戊","sectors":["工业"],"source":"https://example.invalid/portfolio","published":"2026-03-02","verified":true}
```

- event、company、description、investors、published、source 必填，日期为 YYYY-MM-DD。已知交易日填 date，若另有来源可附 date_source。未知时以同组最早核实披露日代替。不要用近期转载刷新旧交易。只按截止日前已知的事实提取。
- 同一轮的不同来源共用 event、company、统一轮次及同一业务画像，每条仅写该文证实的机构。不同交割、同名同轮确认独立时分配不同 event 并标 separate_round 为 true。合并披露用原始多阶段表述，例如“种子轮及天使轮”。不能确定是否同轮时暂缓计分。
- 角色限领投、联合领投、参投、跟投、追投、独投、战略投资。按上述顺序也可使用 lead、co-lead、participated、follower、follow-on、sole、strategic。FA、LP 等角色不计入直接投资。投资关系明确但主次未知填参投。直接竞争或高度疑似竞争标 direct_competitor 为 true，对应机构转待核。若身份与策略都不确定，先复核再推荐。
- mandate 记录机构官网或策略，sectors 使用与项目相同的标签。无日期官网以实际访问日填写并另注 date_basis 为“官网查询日”，不能倒填历史日期。没有交易时仅为拓展线索。

## 在 articles.jsonl 补入反查与接洽证据

初排后由助手检索 `followup_queries`，逐页核实原文，追加记录再复跑。离线脚本检查字段与关联关系，无法独立鉴定网站或内容真伪。以下演示域名会被拒绝。

```jsonl
{"kind":"round_link","earlier":"A-seed","later":"A-angel","consecutive":true,"source":"https://example.invalid/timeline","published":"2026-02-03","verified":true}
{"kind":"person","firm":"Example Fund","name":"Alex Example","title":"Principal","current":true,"position_source":"https://example.invalid/team","tags":["Robotics"],"connection":"deal_team","event":"A-angel","deal_role":"participated","reason":"Named on the industrial robotics deal team","source":"https://example.invalid/deal","published":"2026-02-03","checked_on":"2026-05-01","verified":true}
{"kind":"bp","firm":"Example Fund","channel":"form","value":"https://example.invalid/apply","label":"Submit your pitch","official":true,"accepts_bp":true,"source":"https://example.invalid/ventures","published":"2026-05-01","checked_on":"2026-05-01","verified":true}
```

- `round_link` 指向同一家企业已有的两条融资记录。仅在原文明说或有完整可核时间线时填 `consecutive: true`。只有日期顺序时标 `earlier_only`。同日、合并披露和轮次不明时不推定上一轮。仅录入前轮明确披露的投资方，`also_in_later: false` 代表后轮未查到具名记录。
- `person` 填现职来源、与项目可比的标签或维度、匹配理由和依据。按方向匹配填 `focus`。公开点评填 `commentary`，亲自参与填 `deal_team`，后二者都需提供对应事件。经办人还需原文明确个人主导或参与，并填写 `deal_role` 为 `led` 或 `participated`。不能把机构领投直接归给个人。
- `bp` 填机构官方页面、页面的投递提示和实际邮箱或 HTTPS 表单地址，跨域投递须有官网明示。通用邮箱、私人邮箱、用途冲突或静态占位地址不收录。
- 人员与渠道的 `checked_on` 要与 `as_of` 相同。有日期的报道按原始发布日期填写 `published`，无日期的官网用查阅日，不得倒填。待核和排除机构不提供接洽建议。

## 读分

公开版和带 history 的输入都使用 pipeline.run，输出版本为 company-decay-v4。只比较同一次检索的相对分数。基础脚本 discover.py 仍保留旧实验的线性排序以便对照，不用于公开推荐。

1. **逐笔计算**。近 730 天的每组有效交易给活跃 1、同行业 3、同阶段 2、同城 0、同行业且同阶段再加 5。近 180 天加 1。相同产业链环节加 1、具体应用场景加 2、付费客户类型加 1。年龄相对于截止日次日计算。
2. **产品相似度**。使用同一套标签，去重并剔除软件、平台、机器人等泛词。同行业或识别为上下游时，产品分为 16 × 2 × 共有词数 ÷ 两边具体产品词数之和，保留两位小数。任一方缺少具体标签时产品分为 0。若各有两个具体词，共有一个，获得 8 分。不同语句表达同一产品时应先据原文统一标签，严禁为增加分数补写产品。
3. **案例递减**。每家机构按被投企业 company_id 分组，组内按基础分 base 降序排列，同分按事件编号排序。按匹配度为各轮依次赋予 1、1/5、1/25 等企业内权重 company_weight。全部案例按 base × company_weight 从高到低重排，同分优先企业内权重较高者，再按事件编号排序。排名序号 j 从 0 开始，最终权重 weight = company_weight × 0.5^j。同一家企业的第二、第三强案例最终权重分别不超过 10%、1%。机构加分、交易角色、日期和证据覆盖仍参考所有合格轮次，转载不加分。
4. **机构加分**。上下游 6、同行业场景 3、同行业客户 2。最近出手在 90 天内加 2，91 至 365 天加 1。各取一次，不受案例折扣影响。
5. **领投经历**。同行业且产品、具体场景或上下游存在关联时，明确领投加 4，联合领投加 2。仅同行业时分别加 1 或 0.5，跨行业、跟投、追投、独投及未注明角色均不加不扣。明确寻找领投时上述分值翻倍。只取最强一笔，不能据此推断当前意愿。后续报道补充角色时保留首次参投披露日 first_published，角色采用截止日内最明确的来源，冲突先核实。

counts 是原始命中次数，points 是折算后各项贡献，bonus_detail 是机构加分明细。evidence 展示折算后贡献最高的至多三笔，company_weight 为企业内权重，weight 为最终权重，contribution 为该笔贡献，lead_example 为最强领投证据。events 保存全部交易和来源。原始输入与 result.json 存在技能目录外以便复算。

## 相关交易、相邻轮次和证据覆盖度

只有行业交集或已识别的上下游关系才计入匹配分、活跃度、领投记录、最近投资和近期出手。events、overall_activity、overall_latest 保留全口径交易信息。竞争风险仍先复核。

相邻轮次在案例递减前取同轮次分的一半。同行业加 3.5 分，仅上下游关联加 1 分。种子前、种子、天使、Pre-A、A、B 至 H 依次相邻，Pre-B 同时与 A 和 B 相邻，其余后续 Pre 轮类推。未知、战略、混合、合并多轮没有阶段分，明确限制仍优先。

evidence_quality 与匹配分分开显示。有相关交易、至少两家不同相关企业、同一轮跨来源网站明确点名同一机构、有明确核实的一手交易披露，各 1 分。核实后才在交易标注 source_type 为 issuer（被投企业）、investor（投资人）或 filing（监管文件），否则留空。已知转载用 original_source 标注首发网址，按首发域名计算。网站不同无法保证彼此独立。偏好页、仅日期出处、其他投资方的专属来源不算佐证。0 分待补证，1 分基础，2 分中等，3–4 分较充分。不参与排序或同分筛选。
