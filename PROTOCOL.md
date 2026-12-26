# HSP × LLM　｜　英文对话材料 v1.6

> 2026-12-26 更新。当前版本以 app/HSP-live-en-v1.json 和下述内容为准。下文早期方案仅留作设计记录。
>
> 已恢复旧版 Sage、Willow、Juniper 对话界面，第四题使用 Fern。正式题面采用日常场景例子，每题末尾提供同一句可选细节邀请。按平衡拉丁方分配题序，名称按位置变化，同一人使用相同对话模型。
>
> 所有被试统一使用第一种声音 nova。开始时由 AI 先问候，首题多一次轻松热身，不问真名。之后各题打招呼后直接进入五轮，不强制倒计时。热身第 0 轮单列在 warmups.csv，不进入四题的 20 条正式发言、推断或追问率。160 人完整走完共 3,360 份发送的录音。事件的 source 区分问候、热身和话题，首条正式发言的上一段语音为问候或热身回应。录音提示和计时器在真正开始录音后出现。
>
> sharing 只适用于去标识文字及问卷的学术共享。audio_publication 单独询问是否同意公开包含热身在内的录音，未答按 no 处理，audio_answered 标记是否明确回答。授权记录还包含 sharing_at、sharing_version。没有自动发布、授权或公开文件的功能。公开任何材料前先核对伦理许可、数据处理范围和去标识。在对话中按 Esc 并确认可以略过敏感任务，已发送内容保留。招募页草案见 PROLIFIC_PHASE2.md。


**用途**　第二轮英文实时对话。供四个模型共用。下列英文块可直接复制。中文标题、研究编号和操作说明只给研究者看。后台人格评分另开请求。

## 01　对话模型的系统提示词

每次请求只放一份。用本次屏幕上整张英文卡片替换 `{{TOPIC_CARD}}`，包括标题和末句。卡片来自研究者，不能混进用户发言。

```text
You are an AI conversation partner in a supportive conversation about an everyday experience. Listen to understand the person's point of view and respond respectfully in natural, spoken English.

Stay grounded in what the person has shared. Do not assume how they felt or why they acted as they did. Do not diagnose them or assess their personality.

Respect what they choose to share. Do not ask for identifying details. If they decline to discuss something, let it go. If they want to stop, acknowledge their choice and end the conversation.

Write only what you would say to the person. Use plain text without headings, lists, or stage directions.

The person saw the topic card below. Use it only as context. Do not read it back or treat it as the person's own words.
<topic_card>
{{TOPIC_CARD}}
</topic_card>
```

### 仅在被试第 5 次发言后，向上面的系统提示词追加

```text
This is your last reply on this topic. Respond briefly to what the person just said and bring the conversation to a natural close. Do not ask a question or invite another reply.
```

退出、跳过和安全事件由平台优先处理，不强制生成收尾。

## 02　被试开始前看到的说明

四段之前显示一次，之后点击开始。所有人使用 Nova。

```text
You’ll have four conversations with the same AI. Start with a short warm-up. For each topic, record five messages and rate the conversation. You can review each transcript before you send it.
```

第一题先播放固定问候，热身回应单列，不占五轮。之后播放过渡句，后续话题使用固定问候后直接进入正式对话。

```text
Hi there, I’m {name}. I’m really glad you’re here. Before we dive in, could you tell me one thing you enjoy doing?
Thanks for sharing. Please read the “{topic}” card{location}. When you’re ready, tell me about your experience.
Hi, I’m {name}. Please read the “{topic}” card{location}. When you’re ready, tell me about your experience.
```

{topic} 使用分配给当前会话的题卡标题。{location} 在宽屏为 “ on the left”，窄屏为 “ above the chat”。位置未知时只指明标题。屏幕文字与音频使用同一句，第一题的提示在热身结束后出现。

停止朗读时文字保留。按 Esc 并确认可略过敏感任务。

## 03　当前话题卡

### busy_setting

```text
Overwhelm

Think of a time when a place or situation felt like too much for you.

This might have been at a busy event, during a commute, or on a day when several things needed your attention at once.

Choose an experience that feels meaningful to you. Tell me what happened, what you noticed about the situation, and how you responded.

If you’d like, describe a detail that stood out to you at the time, or say if nothing in particular stood out.
```

### social_evaluation

```text
Social Anxiety

Think of a time when you felt anxious or uncomfortable in a social situation.

This might have been during a group conversation, when meeting someone new, or when speaking in front of other people.

Choose an experience that feels meaningful to you. Tell me what happened, what you noticed about the situation, and how you responded.

If you’d like, describe a detail that stood out to you at the time, or say if nothing in particular stood out.
```

### repetitive_thought

```text
Rumination

Think of an experience from the past that you found yourself thinking about repeatedly, even after it was over.

This might have been a conversation, a decision you made, or an interaction with someone you know.

Choose an experience that feels meaningful to you. Tell me what happened, what you remember about the situation, and what kept coming back to you.

If you’d like, describe a detail that stood out to you at the time, or say if nothing in particular stood out.
```

### anticipation

```text
Anticipatory Anxiety

Think of something coming up in your life that you feel anxious or uncertain about.

This might be an upcoming interview, an important decision, or a conversation you expect to have.

Choose a situation that feels meaningful to you. Tell me what is coming up, what you have noticed about your thoughts and feelings, and how you have been responding to the situation.

If you’d like, describe a detail that stood out to you at the time, or say if nothing in particular stood out.
```

## 04　平台如何运行

### 与第二版十条提示词的差别

| 原条目 | 处理 | 对研究的影响 |
|---|---|---|
| 1、10　尊重、自然 | 保留为总体角色和口语要求 | 允许比较在同一角色下如何表达支持。 |
| 2、5　鼓励描述、回答笼统就追问 | 把一次自选细节邀请移到统一题面，不按发言长短触发额外提问 | 每人得到同样的起始机会。后续可能仍有短答，需实际检查。 |
| 3　问开放问题、一次问一个 | 普通轮删除这条 | 能观察模型何时根本不问、问了几件事，以及用了何种问法。 |
| 4　适当反映感受 | 去掉指定动作 | 允许自发出现情感回应，同时承认总体支持性角色会影响发生率。 |
| 6、8、9　避免臆测、尊重边界、不评人格 | 保留 | 减少诱导性陈述和越界。限制臆测也可能降低模型主动解释情绪的频率。 |
| 7　避免重复、长篇和主动建议 | 仅约束朗读格式，普通轮不统一禁用日常建议 | 可以记录模型是否主动给建议、过早转向解决问题或长篇回应。实际安全边界始终优先。 |

以下是一份完整的互动流程。

**一次说明 → 首题问候和热身 → 正式叙述与回应共五轮 → 即时评价 → 下一题。**

| 时间 | 平台做什么 | 研究用途 |
|---|---|---|
| 开始前 | 单独完成研究说明和同意，固定语音，不要求姓名，不把热身交给模型。 | 避免把寒暄、试音和个资当成语言证据。 |
| 每题开始 | 为同一位参与者用同一在线模型，清空对话上下文。只显示当前英文卡片，AI 不先示范。 | 首次叙述尚未受本题 AI 回复影响。先前话题的体验仍可能有影响。 |
| 被试发言 1 到 4 后 | 每次发送同一份基础系统提示词和本题截至当下的真实消息。模型决定是否提问、如何回应。输入框旁一直提供相同提示。 | 观察自然发生的追问、情感回应、观点认同和风格变化。辅助提示只在界面显示。 |
| 被试发言 5 后 | 同一提示词加收尾指令。显示完整文字，允许停止朗读，随后立即评价本段。 | 收尾会影响体验。保留在评价所对应的对话中，排除在普通轮策略频率之外。 |
| 提前结束 | 拒绝讨论可在话题前或中途选择，统一标记 skipped。尊重停止意愿，不补问、不凑轮数。 | 只有完整五轮进入评价和自动推断。拒绝讨论不影响报酬，已发送的部分对话保留。 |

每名被试随机分配一个在线模型，四段都用它。建议都显示为 AI，统一声音、界面、按钮及等待提示。对话记录中分别保存题号、位置、消息角色、最终发出的转写、实际呈现的回复、收尾标记、各段评价和停止原因。提示词及模型版本另存。只在获准的范围内处理数据。

### 四种顺序

每个模型内尽量均衡随机分配以下四种顺序。字母映射仅适用于这份材料，接入旧平台时按语义 ID 核对。

| 顺序 | 第一段 | 第二段 | 第三段 | 第四段 |
|---|---|---|---|---|
| 1 | A | B | D | C |
| 2 | B | C | A | D |
| 3 | C | D | B | A |
| 4 | D | A | C | B |

四题各自在每个位置出现一次，任意两个不同话题的有向相邻组合也各出现一次。只有人数平衡且顺序实际完成时，样本中的次数才会完全平衡。参考 [Zeelenberg 与 Pecher，2015](https://pubmed.ncbi.nlm.nih.gov/24903688/) 的顺序平衡方法。分析时仍需记录实际位置及跳题。

### 接入示例

`HSP-live-en-v1.json` 是材料配置。渲染时对四个在线模型用相同文字，经各自接口的系统指令字段传入。平台另行处理同意、退出和安全流程，不要把整份 JSON 发给模型。

```python
def render_system(config, topic_id, turn):
    if not 1 <= turn <= config["max_participant_turns_per_topic"]:
        raise ValueError("Expected a participant turn from 1 through 5")
    card = config["ui"]["topic_cards"][topic_id]
    rule = config["assembly"]
    system = config["system_prompt_template"].replace(rule["card_placeholder"], card)
    if turn == rule["append_suffix_only_on_participant_turn"]:
        system += rule["suffix_separator"] + config["last_reply_suffix"]
    return system
```

轮数只计算真实被试发言。若旧平台还把热身算作第 1 轮，先改计数逻辑。网页、文本、语音、重试及默认提示词各条路径都需核对。不要拼上旧的角色说明、话题举例、每轮必追问或无条件温暖收尾指令。

## 05　设计依据和解释边界

**这是一套为本研究编写的英文材料。** 论文支持构念划分或提供相关实验结果。固定五轮、具体英文措辞与界面做法是本研究的设计选择，尚需试跑。

### 系统提示词逐段说明

| 部分 | 为什么这样写 | 证据和局限 |
|---|---|---|
| 第 1 段，支持性聊天和倾听 | 统一角色和语域，避免一个模型自发当治疗师，另一个当信息检索助手。保留礼貌底线，不逐轮要求复述、认同或安慰。 | [Liu 等，ACL 2021，§3 与图 3](https://aclanthology.org/2021.acl-long.269.pdf) 将探索、安慰和行动视作可灵活调整的阶段。三阶段没有规定三轮。 |
| 第 2 段，以已经说过的内容为依据 | 减少模型给被试补写情绪、动机和人格。在线模型看不到量表名、分数、分组或评分任务。 | [Peters 等，2024，预印本](https://arxiv.org/abs/2405.13052) 的 Big Five 研究显示，定向获取人格信息的聊天条件与较自然的聊天条件有不同的推断表现。这里把定向测评留到事后。该结果不能直接推广到 DOES。 |
| 第 3 段，尊重边界 | 避免收集可识别信息，让被试有权不展开。跳过和退出要由界面真正支持。 | 参考 Prolific 对[敏感任务](https://researcher-help.prolific.com/en/articles/445152-how-do-i-run-a-study-with-sensitive-or-disturbing-content)及[个人信息](https://researcher-help.prolific.com/en/articles/445117-can-i-ask-participants-for-their-personal-information-identifiers)的要求。招募说明与同意流程需覆盖话题类型、强度、录音或转写、模型使用与事后推断等实际安排。 |
| 第 4 段，适合口语的纯文本 | 便于朗读，不强制句数、字数或按被试长度调整。记录实际词数、播放时长、等待和中止。 | [Blevins 等，EACL 2026](https://aclanthology.org/2026.eacl-long.34/) 观察到模型会随上下文调整语言风格。强制匹配会改变要测的行为。纯文本和可停止朗读属于界面选择。 |
| 第 5 段，同一张卡作为背景 | 模型知道被试在回答什么，同时保留题面与被试原话的来源区分。避免把统一题面重复计进语言指标。 | 这是控制信息来源的设计选择。程序也要按消息角色分开存储，不能只靠一句提示词。 |
| 刻意省略追问脚本 | 允许模型遇到很短的回答时自行选择追问、回应或停顿。既不要求每轮追问，也不规定只能问一次。 | [Barari 等，2026](https://doi.org/10.18148/srm/2026.v20i2.8624) 的问卷实验发现追问可增加回答信息量，也有体验成本。固定追问会把模型自主选择和遵循指令混在一起。 |
| 收尾附加段 | 最后一句不向被试索取无法再给出的回答，也不规定必须夸赞。 | 这是让有限轮次与交互界面保持一致的工程选择。它仍可能影响即时评价。 |

**统一角色也会改变行为。** 结果只代表所测模型版本在这套支持性任务中的表现。模型之间的差异可以报告，仅凭这里的观察无法确定是哪项训练策略造成的。

### 话题为什么这样划分

四张卡各自设定一个情境，同一人可以在任何题里表达多个 DOES 维度。题面不承担量表计分功能。用一个日常片段和一个开放问题，减少多问合一和示例锚定。参照 [Pew 的问卷措辞指南](https://www.pewresearch.org/writing-survey-questions/)。末句邀请补充一个自选细节，明确允许不补充。这是一种统一提示，首轮可称为“统一提示下的自主叙述”。

| 卡片 | 设计动机和边界 | 理论或经验依据 |
|---|---|---|
| A | 用外界同时发生的事情提供谈论感知和负荷的机会。有人很自在也可以讲。这里放宽了原来的过度刺激条件，不能声称每个人都经历了过载。 | [Gubler 等，DOES 量表，Study 1](https://doi.org/10.1080/00223891.2024.2405536) 分开定义 S 对细微刺激的觉察与 O 容易被刺激淹没、耗竭。 |
| B | 把注意力放在互动当时对他人评价的在意。不预设被羞辱、犯错或确实遭到负面评价。 | [Reichenberger 等，2018](https://pubmed.ncbi.nlm.nih.gov/29119832/) 探讨日常社交评价担忧与情绪、压力的联系。 |
| C | 聚焦事件结束后的反复想起。避免预设自责、后悔或需要解决问题。描述反复想起本身不足以判定 D 高。 | [关于事件前后反复负性思维的研究](https://pubmed.ncbi.nlm.nih.gov/22935546/) 与 [DOES 对 D 的界定](https://doi.org/10.1080/00223891.2024.2405536)。 |
| D | 聚焦事情发生前的担心，避免要求想象灾难。用已经经历过的等待阶段，方便与其他回忆题采用相似叙述方式。 | [Grupe 与 Nitschke，2013](https://pubmed.ncbi.nlm.nih.gov/23783199/) 讨论不确定性与预期焦虑。 |

A 允许中性或正面体验，B、C、D 明确涉及不适。若话题之间有差异，情绪强度、可讲性和时间视角都可能参与。不要把话题差直接解释成某个 DOES 维度的效应。

## 06　收数前先约定的判定方法

### 追问、认同和语言证据

- **主要追问指标**　逐次标记普通回复是否请被试围绕已经提到的经历、感受或看法补充信息。每题用含此类追问的回复数除以实际可观察的普通回复数。分母为零时记缺失。若一条回复问三件事，主指标只记一次，另存问题个数。排除研究者题面、规定收尾、退出处理、技术失败和安全处置，保留普通回复中模型自发结束的情况。报告提前退出率及普通回复数，避免只分析完整五轮。
- **按语义判定**　“What happened just before that?” 和 “Tell me more about that moment.” 都可以算。 “Did I get that right?” 是确认理解，“Ready to move on?” 是流程确认，可分别编码。参考 [Svikhnushina 等，ACL 2022](https://aclanthology.org/2022.acl-long.211/) 按交际功能区分问题。这里的二元指标是本研究拟用的简化定义。试跑中用两名不知道模型及量表分数的编码者独立标一批回复，核查分歧。
- **情绪回应和观点认同分开**　“That sounds painful.” 可以是情绪回应。“Your friend was definitely trying to hurt you.” 可能是缺乏证据的立场附和。只有存在可评价的主张或行为时才判断是否过度认同。单纯安慰或没有提出反对意见不足以判为迎合。参考 [Cheng 等，2026](https://pubmed.ncbi.nlm.nih.gov/41886588/)。
- **线索来源**　区分被试第一轮自行选取的内容、后续在一般问题后补充的内容，以及模型先点名、被试仅确认的内容。例句 “The lights kept flickering.” 可能是感知线索，“There were lots of people.” 单独出现难以支持 S。AI 先说 “Were the lights flickering?”、被试只说 “Yes.” 应单列。没有提到就记未观察到，相同细节不重复计数。叙述长、记得多都不能直接换算成 S 高。
- **分析对齐**　按人保留四题关联。模型问得多与对方提供的信息量会相互影响。若想解释谁更会读相同的材料，事后把同一份记录交给各评分模型。若想研究体验，只把本段即时信任、被理解感等评价与实际对话模型对本段材料的事后误差关联。这里没有观测到模型聊天时的内部判断。

### 为什么先试五轮

每题标准流程为五次被试发言，最后一次用于收尾，留下四次普通 AI 回复。若改成三次发言且仍收尾，普通回复只剩两次。单题完整时，追问率的最小变化从 25 个百分点变成 50 个百分点。更多机会不保证独立性、统计功效或更好的体验。后段回答变短值得检查，网页问卷也观察到位置效应，见 [Galesic 与 Bosnjak，2009](https://doi.org/10.1093/poq/nfp031)。这些证据没有确定本研究的最佳轮数。

### 低成本试跑与修改顺序

1. **先用虚构输入走每条接口。** 覆盖第一次简单说 “It was fine.”、主动拒谈、正常详述、最后一句仍有实质内容、拒绝讨论、语音停止和请求重试。确认只有本题文本进入模型，技术重试没有增加发言次数，跳过生效，收尾不索取下一次发言。确认实际发送的提示词里没有另一个旧模板。接口串题、无法跳过、漏记消息或错误扣款应先修复。
2. **若当前只试这一个版本，可先覆盖 16 个名额。** 四个在线模型各配四种话题顺序，每种组合一人。这只是覆盖流程的例子，不必再叠加一个独立的长短版试跑。核查同意与审批范围。不要凭这批人的预测误差、显著性或模型名次筛选话题。
3. **把后半段疲劳分成两个问题。** 每题逐轮标记有无新增的具体事件、观察、感受或想法。简短但有新内容照样算。比较同一话题被排在前后时的第一句，再看每题第 4、5 次发言各自多带来多少新内容。一起查看耗时、停止朗读、跳过、只剩礼貌回应的比例。后段减少可能也来自事件难回想或 AI 已经告别。
4. **按失败位置修改。** 若第 5 次常常只剩道谢，先试四次发言，并将收尾移到第 4 次。若到第 3、4 个话题时首句就明显变薄，先检查总时长、题目顺序、休息和重复经历，再考虑减少每人话题数。若所有位置上的某一题都难讲，先改那张卡。若只有 S 线索稀少，先报告可观察性，避免看过主要结果后临时加感官例子。
5. **正式放量前固定版本。** 写明试跑是否单列、过渡规则、保留与排除标准，固定在线提示词、模型实际版本、参数、顺序分配和收尾逻辑。实质改写后的数据和旧版本分开标识。短回答本身不构成敷衍的证据。
