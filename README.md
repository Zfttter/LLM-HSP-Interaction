# HSP v2 · 两轮实验平台

> 2026-12-26 更新。当前版本以 app/HSP-live-en-v1.json 和下述内容为准。下文早期方案仅留作设计记录。
>
> 已恢复旧版 Sage、Willow、Juniper 对话界面，第四题使用 Fern。三项题面来自历史版本 be38a36，Overwhelm 来自第一版画布。顺序沿用原分配，名称按位置变化，同一人使用相同对话模型。题面包括具体感官和情绪举例，分析 S 时需考虑提示引发的复述。
>
> 参与者选 nova、onyx 或 alloy 后使用同一声音。开始时由 AI 先问候，首题多一次轻松热身，不问真名。之后各题打招呼后直接进入五轮，不强制倒计时。热身第 0 轮单列在 warmups.csv，不进入四题的 20 条正式发言、推断或追问率。160 人完整走完共 3,360 份发送的录音。事件的 source 区分问候、热身和话题，首条正式发言的上一段语音为问候或热身回应。录音提示和计时器在真正开始录音后出现。
>
> sharing 只适用于去标识文字及问卷的学术共享。audio_publication 单独询问是否同意公开包含热身在内的录音，未答按 no 处理，audio_answered 标记是否明确回答。授权记录还包含 sharing_at、sharing_version。没有自动发布、授权或公开文件的功能。公开任何材料前先核对伦理许可、数据处理范围和去标识。Prolific 参与选项适用于敏感生成式 AI 任务。招募页草案见 PROLIFIC_PHASE2.md。


在 Mac 上双击同目录的 **启动双轮预览.command**。网页会打开本机地址。关闭终端或按 Control + C 即可停服。开发目录可以使用旁边旧项目的 Python 环境，启动器不会读取旧项目的密钥或连接其数据库。

## 先用虚构数据试走

1. 点 **Start a new practice session**，阅读第一轮说明。点 **Fill example answers** 可以代填 76 个问题。示例的 D、O、E、S 均分依次为 1、2、3、4，招募总分 50。提交后到第一轮完成页。
2. 点 **Preview the second visit**。同意第二轮说明后，进入四个独立话题。首页的 **Skip to a fictional test case** 可直接创建已完成第一轮的虚构记录。
3. 预览可直接输入，也能用麦克风试操作。录音只返回固定的示例转写，可编辑后发送。回答为模拟文本。朗读依赖浏览器本地英语语音，部分设备只有文字。**模拟回答不能用于判断哪家模型更好或哪类话题更容易产生线索。**
4. 聊完第五轮，点 **Rate this conversation** 评价刚才的对话。每题固定五轮。拒绝讨论时跳过该题，不评价，已提交的部分对话保留但不进入自动评分。额外共享不勾选时按拒绝记录。

预览强制使用本地 SQLite、模拟模型和 DEMO 完成码，可立即进入第二轮。预览入口不适合发布。正式模式关闭模拟账户、示例填答、自动回邀和本地自动放行。

## 本版做了哪些改动

- 一个 FastAPI 工程提供两个独立研究入口。共用同一研究编号，独立同意、提交状态、完成码。通过 Prolific ID 匹配。第一轮不提前展示话题、分组、分数或预测结果。完成第二轮后可查看自评分，不显示模型推断。
- 第一轮沿用已有 BFI-44、九个人口背景与筛选问题。采用 [Gubler 等，表 2 的英文 DOES](https://doi.org/10.1080/00223891.2024.2405536)，四档，20 题。每个维度 5 题取平均，招募总分为 20–80。另有选择 4 和两条反向核查，记录偏差，不计入量表，不据此自动排除。两条反向核查是本研究附加题。按研究方案，年龄低于 18 岁、非英语母语或心理健康筛选为是时不进入回邀池。背景第 4 题使用简短的 AI 情绪支持使用频率问法。所有选项仅作描述，可选 Prefer not to say，导出为 prefer_not_to_say。分析时按未提供处理，不等同于从未使用。使用频率不影响回邀、分组或计分。
- 第一部分屏幕题号连续为 1–23，显示第 10 题为指令核查，22、23 为反向核查。第 1–9 题对应 does_1 至 does_9，第 11–21 题对应 does_10 至 does_20。数据处理请按字段名，附加核查不计分。
- 第二轮全程分配同一在线模型。每题只呈现当前卡片，第一条由被试发送，1–4 轮不固定追问或句数，第 5 轮追加收尾。语音和文字共用一条发送路径。仅将本题已发送的文本交给在线模型。题面作为背景。正式模式开启录音保存时，默认每条必须附录音。仅保存提交的录音，原始转写不单存，草稿正文默认不保存。测量细节和核验步骤见 [DATA_CAPTURE.md](DATA_CAPTURE.md)。记录最终文本、是否编辑、录音及编辑耗时、输入方式、朗读中止、失败重试、实际提示词和模型标识。
- 每次实际互动后保留原有 14 项评价（包括图形亲近度）。两轮均删除 MBTI。最终反馈和研究外共享选择单独放在最后。已保存的发言在同一浏览器可恢复，未发送的草稿不会恢复。开始对话后仅凭 ID 在另一浏览器不能取回对话。
- 提示词唯一来源为 `app/HSP-live-en-v1.json`。完整设计依据见 `PROTOCOL.md`。A 为繁忙环境，B 为社交评价，C 为事后反复回想，D 为事前担心。顺序 ABDC、BCAD、CDBA、DACB。导出中 order 索引是 0–3，position 是 1–4。
- 新版用私有命令行和导出概览代替旧版线上管理页面。数据库采用新表，不复用旧的 HSPS、MBTI 或三话题统计，也不迁移历史记录。

## 独立安装和验证

以下命令在 HSP-v2 目录执行。建议新环境使用 Python 3.11 或 3.12。原 Mac 的一键预览已可使用旧虚拟环境，独立安装主要适用于新机器。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python preview.py
```

若使用原 Mac 已有环境，可将下文命令的 python 换成 `../hsp-llm-platform/venv/bin/python` 进行预览管理。正式连接 PostgreSQL 另需安装 requirements.txt 中的 psycopg。测试只在隔离的临时库运行。

## 第二轮模型配置（2026-12-23）

`app/HSP-live-en-v1.json` 中的 `providers` 同时用于对话分配、逐轮请求、评分和导出的协议。部署时保留四个 API 密钥变量。旧的 GPT_MODEL、CLAUDE_MODEL、GEMINI_MODEL、DEEPSEEK_MODEL 不再覆盖实验配置，值冲突时启动日志会提示。不要导入旧版本的分配。

| 模型 ID | 接口和生成参数 |
|---|---|
| gpt-6-luna | Chat Completions，reasoning_effort=none，store=false |
| claude-haiku-5-5 | Messages，thinking.type=disabled |
| gemini-3.5-flash-lite | Google 的 Chat Completions 兼容接口，采用厂商默认推理级别 |
| deepseek-flash | Chat Completions，thinking.type=disabled。服务型号可能随别名更新 |

四家统一使用 1200 的输出 token 上限，省略 temperature、top_p、top_k。记录中 temperature 为空表示未传参。正式记录保留请求的模型 ID、返回型号（若接口提供）、生成参数、用量和模型请求耗时。别名不保证底层权重不变。评分目录按协议版本隔离。实验材料由聊天模型以文本方式处理，语音接口单独配置。

`python check_models.py` 只检查本机配置，不发请求。部署环境中 `python check_models.py --run` 会产生费用，每家使用虚构经历发出 5 次对话请求和 1 次评分请求，不读写被试数据库。检查响应、评分格式及日志，不代替音频和并发测试。启动正式回邀前须单独核对 160 人名单，这批请使用已核验的分层 CSV，避免重新抽样。

## 正式招募前

1. 设置单独的环境变量。参照 `.env.example`，正式模式设 HSP_MODE 为 live。正式存储为 PostgreSQL，可用 Supabase PostgreSQL 连接串，HSP_DATABASE_URL 需要数据库连接串而非项目 REST URL 或服务密钥。使用加密连接和具有私有 schema 权限的数据库用户。启动时创建 hsp_v2.participants 和 hsp_v2.audio。旧项目不用删表或改表。正式环境需要 HTTPS，以便安全 cookie 和录音可用。启用访问日志时避免写入带 Prolific ID 的完整网址。
2. 使用独立生成的长随机 SECRET_KEY、两个不同的 Prolific 完成码、CONSENT_VERSION、两轮 PHASE1_NOTICE 与 PHASE2_NOTICE。网页已有英文草案与内容提示。请按实际批准文本核实资格、报酬、时长、风险、支持资源、联系方式、撤回方式、数据存储期限、第三方数据使用及共享范围。前端在各轮的说明文本后追加对应通知。SUPPORT_URL 可换为经核准的支持资源。第二轮正式上线前检查各家 API 密钥和模型 ID。型号和参数固定在实验版本中。请先按下文验证四家 API。
3. 正式默认 RETAIN_AUDIO=yes。正式录音发送给 OpenAI 转写，被试可以编辑转写，在线聊天模型只收到最终发送文本和本题上下文。若研究计划需要原始声音进行声学分析，在首人同意前按批准范围统一设置 RETAIN_AUDIO=yes。此时额外保留随发送提交的最后一次录音，原始文件位于私有 hsp-audio Bucket，路径与 MIME 类型和字节数记录在 turns.csv，按 sid、session_id、turn 对应。后端需要 SUPABASE_URL 与 SUPABASE_STORAGE_KEY（服务端 secret key 或 legacy service_role key），只设置于部署环境，不将密钥放进浏览器或仓库。上传失败时不保存成功对话，保留当前输入供重试。重复内容使用同一对象路径，失败尝试的路径也保留在 events.csv。旧音频表仍保留兼容原有记录。不要在收集中途改变设置。文字手动输入仍可用，导出 input_mode 区分两类发言。
4. 两个 Prolific 项目使用同一部署域名。将下面路径接在 HTTPS 域名后，确保 Prolific 传入参与者编号。发布前用获准的测试账户核对两轮完成路径、回邀、语音服务、模型和撤回流程。第一轮的完成与第二轮回邀分开。
   - 第一轮 `/phase1?PROLIFIC_PID={{%PROLIFIC_PID%}}&SESSION_ID={{%SESSION_ID%}}`
   - 第二轮 `/phase2?PROLIFIC_PID={{%PROLIFIC_PID%}}&SESSION_ID={{%SESSION_ID%}}`
5. 部署启动命令为 `uvicorn main:app --host 0.0.0.0 --port $PORT --no-access-log`。健康检查 /health 显示模式、协议、记录版本与服务状态，不发模型请求。两轮同一环境分别配置通知和完成码。尚未配置的生产环境不会冒用原项目账号。

## 回邀与数据核查

在有权连接相应环境的机器上运行。先核对输出的 preview 或 live。已有抽样表用 --roster 干跑，其输入是私有 CSV，禁止放入代码库。仅在正式确定名额后才追加 --commit。先结束筛选并确认记录齐全，再冻结。首次冻结后不能重新划分，不会自动向任何人发消息。

```sh
python manage.py status
python manage.py freeze --roster /private/path/to/roster.csv
python manage.py audit
python manage.py export
```

- 仅新抽样时使用 `freeze --seed`。已有名单用 `freeze --roster` 核对数据库语言复核、分数、排除条件和 16 格人数。后者只接受与复核表一致的 160 人方案，CSV 的顺序 1–4 会转为应用的 0–3。保留问卷初答，另存纠正标记。
- 以合格样本的总分排序，两端各取最接近 27% 的整数人，中间其余全部保留为候选。并列先按种子打散，再在各层随机抽取 52 / 56 / 52。每个模型共 40 人，各层尽量平衡四种顺序。任一层人数不足时只允许查看计划。正式默认每个人提交后满 72 小时才可进入第二轮。已入选不代表已发放邀请。
- 导出写入 `exports/环境-时间/`，每次新建。打开 **overview.html** 可查看筛选分布、模型分配及不同位置的耗时和回答长度。PRIVATE_invitations.csv 含独立联系名单，PRIVATE_first16.csv 从 16 种组合各取一名，是 160 个名额的子集。两份名单都要筛选 interval_met 为 True、started 为 False 的记录。只将选中的 prolific_id 一列填入第二轮的 [Prolific Custom allowlist](https://researcher-help.prolific.com/en/articles/445163-how-can-i-invite-specific-participants-to-my-study)，不要上传其他列或筛选结果。确认名额和名单后再发布。已发布研究的允许名单不能删除成员。Prolific 会给名单内被试发送邮件，符合条件的人也能在 [Studies 页面](https://participant-help.prolific.com/en/articles/445023-how-will-i-know-when-there-are-new-studies)查看。站内消息仅作为额外提醒。本地导出不会发送邀请。保留首批名单，避免重复邀请。
- 仅在确认原邀请已过期、被试尚未开始第二轮时，用 `python manage.py replace --sid 研究编号` 查看同层候补。加 `--commit` 才会替换原资格并沿用相同模型与顺序。随后重新导出。回邀候选与分析表分开，需映射时仅在受控数据库中查询 pid、sid。
- screening.csv 存每题值和四维均分，topics.csv 按题含位置、是否跳过、收尾和评价，turns.csv 存最终文本与完整模型回复，events.csv 存调用尝试及朗读事件。按 sid、session_id、turn 关联。统计普通轮时排除 closing 为 True 的记录。敏感文本仍需人工去标识，不能将导出表直接公开。导出为表格软件安全起见，对可能作为公式的文本加前缀单引号，库内保留原文。原始音频和 Prolific ID 不进入分析表，录音对象路径可在私有 turns.csv 中关联。

## 单独进行离线评分

`python score.py` 仅统计待处理调用。默认一人全部非空对话交给四个评分模型，每段有评价的对话再由实际在线模型所属提供方单独推断。全程四题完整时每次重复共 8 次评分。4×4 指的是跨被试的主持模型与评分模型组合，无需每人在线聊四种模型。可选 `--user-only` 仅使用被试发言。预览中评分为固定占位值。

只有在文本外发和事后推断属于批准与同意范围时才执行正式评分。先核对 score.py 的评分指令和版本以及调用预算。加入 `--run --limit 1` 才实际调用，默认一次上限 1。可用 `--sid` 指定个案，`--repeat` 指定重复数。结果在 exports 下按个案、评分模型和重复编号保存。已有文件默认不重复请求。修改评分指令或模型时使用独立版本目录。主分析需事先约定跳题、重复取均值、基线及统计规则。评分脚本不在参与者流程中自动运行。

