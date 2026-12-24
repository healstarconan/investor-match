# Investor Match

[English](README.md) · **简体中文**

给 AI 助手一段公司简介，就能看到值得先聊的投资机构、各自投过的相关项目，以及第一次沟通时值得问的问题。

[下载 investor-match.zip](https://github.com/conanself/investor-match/releases/latest/download/investor-match.zip) · [版本记录](https://github.com/conanself/investor-match/releases) · [反馈问题](https://github.com/conanself/investor-match/issues)

## 直接试一次

使用支持 Agent Skills、联网搜索和 Python 3.9 及以上版本的助手。Skill 使用助手自带的搜索工具和 Python 标准库，无需自备投资机构数据库或额外申请搜索 API 密钥。

1. 下载上方压缩包。支持导入 Skill 压缩包的助手可以直接导入。
2. 使用 Codex 时，将解压得到的 `investor-match` 文件夹放进 `~/.agents/skills/`。确认 `~/.agents/skills/investor-match/SKILL.md` 存在，再开启新会话。
3. 说清楚产品、客户和融资计划。一句话也可以开始。

> $investor-match 我们在杭州，为工业机器人厂商提供仿真测试软件，已有两家付费客户，计划融资 1000 万元天使轮。请找三家有领投经验的机构，附上投资案例和原文，标出可能的竞争关系。

**输出示例 · 机构和交易均为虚构**

| 机构 | 匹配依据 | 首次沟通建议 |
| --- | --- | --- |
| 示例基金甲 | 2026 年 5 月领投一家工厂仿真企业的天使轮，该企业主要服务系统集成商。 | 你们也会投资直接卖给机器人厂商的独立测试工具吗？ |

实际检索时会附上披露原文。报告默认跟随提问语言，也可以另行指定。比如用中文寻找美国投资机构，助手会用英文检索当地资料，再用中文给出结果。

## 名单怎么产生

- 推荐名单要求有相近产品或具体应用场景的交易依据。只有行业或上下游关系的机构保留为研究线索。机构数与可比企业数分别统计。
- 助手在目标市场查找同类企业融资、上下游项目和机构公开投资方向，阅读原文，核实各家机构在当轮的角色。
- 评分脚本合并同轮的多篇报道，比较近 730 天的投资案例。重点看产品、阶段、使用场景和客户类型。同一家企业按匹配度保留最强一轮，第二、第三轮先分别按 20%、4% 折算。再将全部案例按折后分数排序，权重逐笔减半。因此同一企业第二强的案例最终权重最多为 10%。
- 有明确领投记录的机构比联合领投获得更多加分。明确提出要找领投方时，这项加分翻倍。可能投资过直接竞品、名称存在歧义的机构单列待核。

分数仅用于本次检索内的相对排序。不同市场的公开信息覆盖程度不同，基金当前投资范围、单笔出资金额和剩余额度仍需向机构确认。Skill 不会代为联系投资人。请使用可公开的简介，在公开反馈中隐去商业秘密和个人信息。

匹配分只计算相关交易，相邻轮次部分计分。另列 0–4 分的证据覆盖度，不参与排名或破同分。

## 从案例找到合适的人

助手会从同类企业的后一轮融资反查上一轮，列出当时的投资方和明确再次参与的机构。对入围机构，核对投资人的现职、方向、是否亲自参与案例，再查官网指定的 BP 邮箱或申请表。仅有公开点评时标为发言人，查不到的留空。

由助手执行 `followup_queries`，补入来源后复跑，分别查看 `round_history` 和 `outreach`。新增交易按原规则评分，联系人与投递渠道均不加分。

## 复算一次匹配

助手会自动生成输入文件。需要复算时，在技能目录运行以下命令，将路径换成当次保存的文件路径。

```sh
python3 -B scripts/web_match.py /path/to/project.json
python3 -B scripts/web_match.py /path/to/project.json /path/to/articles.jsonl > result.json
```

第一条命令生成检索词，第二条使用已保存的证据离线评分。项目文件 `project.json` 中，`language` 指定报告语言（`en` 或 `zh-CN`），`market` 指定目标市场，`terms` 保存经脱敏的当地语言检索词。中英文标签、融资轮次和证据要求详见[输入与评分说明](references/web.zh-CN.md)。

<details>
<summary>离线示例、兼容接口与测试</summary>

已整理好 `history` 历史交易时，可运行 `python3 -B scripts/match.py assets/verified.json`。旧版 `rounds` 接口保留原评分规则，可运行 `python3 -B scripts/match.py assets/demo.json`。两份示例均为虚构数据。已授权的内部复核文件须保存在技能目录外，生成公开结果时省略 `--internal`。

```sh
python3 -B test_language.py
python3 -B test_web_match.py
python3 -B test_ranking.py
python3 -B test_p0.py
python3 -B test_outreach.py
python3 -B test_pipeline.py
```

</details>

[MIT 许可证](LICENSE) · [星海资本](https://capital.healstar.online/) 开发与维护
