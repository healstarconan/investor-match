# Seedlist · 找投资人

把公司简介贴给支持 Skill、联网搜索和 Python 3.9+ 的助手，看看哪些机构值得先聊。每家给出匹配理由、可点开的案例和一个值得问的问题。

## 直接试一次

[下载 investor-match.zip](https://github.com/healstarconan/investor-match/releases/download/v0.1.0/investor-match.zip) · [版本记录](https://github.com/healstarconan/investor-match/releases) · [反馈问题](https://github.com/healstarconan/investor-match/issues)

解压后将含有 `SKILL.md` 的 `investor-match` 文件夹放入技能目录。Codex 用户可放在 `~/.agents/skills/`，然后开启新会话。支持导入 Skill 压缩包的助手可以直接导入。

只需提供可公开的公司简介。请勿在公开 Issue 中粘贴 BP、客户名单、联系方式或未披露财务数据。

> $investor-match 我们在杭州，为工业机器人厂商提供仿真测试工具，已经有两家付费客户，准备融天使轮。先帮我找 3 家值得聊的机构。

也可以只写一句话，后续再补轮次和金额。

## 联网评分版

助手用自身搜索工具阅读融资公告与投资机构网站，自动生成本次临时输入。脚本将同一轮的报道合并，识别直接参投方，调用现有历史评分器，输出相对分数、证据、待核和排除结果。无需星海资本数据库、机构名册、额外的搜索密钥或 Python 依赖包。搜索质量取决于宿主能访问的公开网页。脚本本身不发起网络访问。

输入公司简介即可，不需要用户准备 JSON。若要复核一次结果，在技能目录运行以下命令。把路径换成该次匹配的文件路径。

```sh
python3 -B scripts/web_match.py /path/to/project.json
python3 -B scripts/web_match.py /path/to/project.json /path/to/articles.jsonl > result.json
```

第一条生成脱敏查询，第二条把助手核实的网页记录送入评分器。详见[输入与计分](references/web.md)。输出的分数取决于本次检索覆盖面，不能当作融资成功率。同名主体、竞争风险和出资额需要额外核实。项目融资总额不会被当成单家投资额。

## 本地验证

```sh
python3 -B test_web_match.py
python3 -B test_ranking.py
python3 -B test_pipeline.py
```

测试数据为虚构样例。发布包不包含业务数据库、真实联系人或用户项目。下面的旧接口供已有结构化数据的用户复算，联网匹配只走 web_match.py。

## 历史匹配与机构复核


推荐从 python3 scripts/match.py assets/verified.json 开始。甲有同类案例，乙仅是拓展线索。输出 research_order 只包含通过机构审核的研究对象，依照具体产品相似度、递减后的案例贡献和机构加分排序。以 id 关联 ranked 的详细证据。leads 仅是拓展项的子集，不单独累加。每家最多展示三笔，activity 计所有有效独立交易。排序分可超过100，不代表概率。缺少主体资料时转 review。机构字段和内部文件与下方基础模式相同。

project.date 为预测日，只读之前的历史。history 中 event 为唯一轮次，company_id 必须跨轮次一致，investors 为已核实的机构 ID 数组。description 是业务简介。可以用 tags 覆盖行业，dims 下用产品、产业链、场景、客户四个数组更正标签。空数组表示核查后未确认，未提供的字段会按关键词初筛。date、published、verified_on 均用 YYYY-MM-DD。金额统一币种与单位。blocked 数组是项目指定排除的机构 ID。脚本不联网，链接内容与联系人身份需另行人工核查。

## 基础模式离线样例

在本目录使用 Python 3.9 或更新版本，无需安装依赖。

```sh
python3 scripts/match.py assets/demo.json
```

演示中所有机构、交易及网址均为虚构。预期甲、乙按序进入候选，丙被拦截，丁待核。甲的两条报道只算一轮。乙的一笔旧交易和一笔截止日后才披露的交易均不计入近期案例。

## 录入公开资料

参照 [demo.json](assets/demo.json) 在项目目录外另建 UTF-8 JSON 文件，将 `demo` 改为 `false`。所有日期使用 YYYY-MM-DD。

| 字段 | 规则 |
| --- | --- |
| `as_of` | 本次检索的截止日，包含当日 |
| `project` | `sector`、`stage`、`region` 分别为行业、阶段、区域。统一标签后精确匹配，未知值留空 |
| `institutions` | 每家含唯一字符串 `id`、`name`、偏好列表 `sectors`、`stages`、`regions`、公开证据链接 `source` 和核实日期 `verified_on` |
| `decision` | 每家机构的人工审核结论。确认符合硬性条件填 `clear`，强冲突填 `block`，证据不足或矛盾填 `review`。偏好列表只用于比较，明确排除项须在此判定 |
| `rounds` | 每条记录包含统一交易编号 `event_id`、机构编号 `investor_id`、行业 `sector`、交易日 `date`、披露日 `published`、公开原文 `source`。同轮不同报道沿用同一交易编号，多家机构分别记录 |

脚本先检查人工审核结论和证据字段。无行业证据默认待核。若近730天有至少两起交易且阶段或地域匹配，标为拓展线索，不能当作行业推荐。priority 为探索排序，按活跃交易数（最多12起）乘20加证据分降序，同分按 ID。仅在同一覆盖范围内比较，数据不全时分开展示行业名单与拓展名单。机构行业、阶段、地域各24、12、6分。近730天最相似同业案例基础10分，同阶段加14，同地域加8，近期加0至12分线性递减。另有独立案例每起加2分，上限8分。交易可填 stage、region。项目 ticket 是单家出资目标，机构 ticket_range 是同单位上下限数组，currency 相同且范围符合加6分，超范围复核，未知单列。机构 conflict 或 hard_mismatch 为真则暂停推荐。分数仅用于排序。每家机构按交易编号去重，保留多条来源。脚本不访问链接，无法自动验证事实、抽取简介或识别别名。

## 可选的内部复核

把已获授权的复核文件保存在项目目录外，仅用机构 ID 和审核状态。下列示例全为虚构。

```json
{
  "a": {"decision": "block"},
  "b": {"decision": "clear", "checked_on": "2026-06-01", "valid_until": "2026-06-30"}
}
```

```sh
python3 scripts/match.py assets/demo.json --internal ../checks.json
```

内部模式单独输出 `mode=internal`，仅用于内部决策。明确拦截优先，过期、未来或不确定的内部记录转待核。有效的内部确认不能解除公开审核限制。未列入复核文件的机构沿用公开结论。内部状态和名单变化也属私域信息，请勿对外分享。生成公开版时单独使用公开输入，省略 `--internal`。不要把真实文件或输出加入分发包。


## 公开版与历史模式的评分

[查看完整评分规则](references/web.md#读分)。具体产品重合最多 16 分。每家从最匹配的案例开始，每多一笔权重减半。同行业且有相近产品、场景或上下游关系时，领投加 4 分、联合领投加 2 分，明确寻找领投时翻倍。只取最强一笔。不同版本分数不可直接对比投资概率。旧 rounds 接口只用于兼容演示。

每轮可用 proofs 将证据精确关联到投资方，如下所示。未提供整个 proofs 字段时使用该轮统一来源，角色缺失保持未知。已开启逐机构模式时，未列出的投资人不计入。

```json
{"proofs":{"F1":{"role":"联合领投","published":"2025-12-02","source":"https://example.invalid/1"}}}
```

执行 python3 test_pipeline.py 自检。示例、测试与分发包不包含企业私域文件。
