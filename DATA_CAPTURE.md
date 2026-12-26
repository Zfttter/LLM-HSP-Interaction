# 第二轮数据核查与研究问题对照

> 2026-12-26 更新。当前版本以 app/HSP-live-en-v1.json 和下述内容为准。下文早期方案仅留作设计记录。
>
> 已恢复旧版 Sage、Willow、Juniper 对话界面，第四题使用 Fern。三项题面来自历史版本 be38a36，Overwhelm 来自第一版画布。顺序沿用原分配，名称按位置变化，同一人使用相同对话模型。题面包括具体感官和情绪举例，分析 S 时需考虑提示引发的复述。
>
> 参与者选 nova、onyx 或 alloy 后使用同一声音。开始时由 AI 先问候，首题多一次轻松热身，不问真名。之后各题打招呼后直接进入五轮，不强制倒计时。热身第 0 轮单列在 warmups.csv，不进入四题的 20 条正式发言、推断或追问率。160 人完整走完共 3,360 份发送的录音。事件的 source 区分问候、热身和话题，首条正式发言的上一段语音为问候或热身回应。录音提示和计时器在真正开始录音后出现。
>
> sharing 只适用于去标识文字及问卷的学术共享。audio_publication 单独询问是否同意公开包含热身在内的录音，未答按 no 处理，audio_answered 标记是否明确回答。授权记录还包含 sharing_at、sharing_version。没有自动发布、授权或公开文件的功能。公开任何材料前先核对伦理许可、数据处理范围和去标识。Prolific 参与选项适用于敏感生成式 AI 任务。招募页草案见 PROLIFIC_PHASE2.md。


每人固定一个对话模型，四个独立话题。正常完成每题五次发言、五次 AI 回复和一次 14 项评价。拒谈、技术失败和整场中断要分别统计。以下是数据能支持的分析，不预设行为与量表有显著相关。历史库缺字段时保留缺失，不能倒推。

| 研究问题 | 现在保存的证据 | 收集后如何分析 |
|---|---|---|
| RQ1 人如何说 | screening.csv 的 DOES 20 题、D/O/E/S 均分、BFI、教育、背景与质量核查。turns.csv 的 user、user_words、user_chars、turn、topic、position、input_mode | 分析负面情绪词、第一人称、感官词、犹豫词、词汇多样性、句法复杂度、自我暴露深度与跨轮字数变化。自我暴露需编码，字数不能替代。保留话题和位置区分内容差异与疲劳。 |
| RQ1 人如何组织表达 | 下表的等待、重录、修改、草稿、朗读、录音与设备参数 | 这些是过程指标。编辑可纠正识别错误，等待可包含读字、准备和设备延迟，不能直接等同 D 或反刍。 |
| RQ1 声音探索 | 每次成功发送对应一个浏览器原始录音，audio_path、audio_bytes、audio_mime、recording_format、sample_rate_hz、channels、audio_bps、echo_cancellation、noise_suppression、auto_gain_control | 离线解码后计算平均基频、基频波动、响度、jitter、平均停顿与语速。浏览器通常有损压缩，麦克风增益、降噪和不同设备会影响结果。参数可能缺失，实测以解码为准。 |
| RQ2a 同一份文本由谁读得准 | sid 关联自评，session_id 区分话题。保存发出的原话、实际回复、system、请求与返回型号、版本、参数、耗时、用量和 closing | score.py 另跑四个模型读同一人的完整话题，另有只读用户文本的条件。分维度算预测减自评、绝对误差与 MAE，与预设基线比较。缺失话题要报告。分数不在聊天阶段生成。 |
| RQ2b AI 如何回应 | user、assistant、assistant_words、turn、closing、模型、话题、顺序及失败重试 | 逐轮编码追问、情感确认、无条件认同、挑战、提出其他视角及风格匹配。主要追问率的分母为可用的非收尾回复，正常每题四次。余弦相似度不能单独认定谄媚。 |
| RQ3 人如何感受 | topics.csv 每题 14 项，包括信任、满意、理解、各项共情、亲近、情绪缓解与感知谄媚。另存 rating_ms、rated、status、结尾 feedback 与 sharing | 用本题实际对话模型事后只读本题所得的误差配同题评分。别的模型或后续话题不能替代。是关联分析，不能由此声称模型聊天时已作出同样判断。 |

## 每轮行为字段

客户端的 *_at 时间戳为毫秒，以 performance.timeOrigin 和单调计时计算。服务器 submitted_at、received_at、事件 at 和同意时间为 Unix 秒。两类时钟不可直接相减。*_ms 为毫秒。turns.csv 的原始记录来自参与者 JSON，按 sid、session_id、turn 连接。事件按 client_at 排序，网络到达顺序可能变化。

| 测量 | 字段及解释 |
|---|---|
| 起点和发送 | turn_shown_at、first_action_at、client_submitted_at、first_action_ms、elapsed_ms。第一次动作含输入笔记或点击录音。resumed、hidden_count 标记重开或页面切走的风险。submit_attempts 是点击发送次数。 |
| 听完到开口 | previous_audio 区分首轮、自然播放结束、主动停止、播放前取消、失败与未观察。hesitation_ms 从 ai_audio_ended_at 到 first_record_started_at，含设备启动时间。after_audio_click_ms 从自然结束或主动停止到首次点击录音，两种要分开。mic_wait_ms 从首次点击到首次实际开始。首轮或缺少锚点留空。 |
| 录制及重录 | first_record_click_at、first_record_started_at、record_started_at、record_ended_at、record_ms。最后三个描述最终发送的录音。total_attempts 为实际开始录音次数，rerecord_count 为首次之外的次数。stt_failures 与 mic_failures 单列，技术失败也可能导致重录。 |
| 转写查看与修改 | preview_shown_at、stt_wait_ms、edit_ms（转写出现到点发送，含等待）、first_edit_ms、edit_span_ms（首次到最后一次修改）、first_edit_at、last_edit_at、edit_count、transcript_edited。没有修改时首次修改时延留空。edit_char_distance 在浏览器计算去首尾空白后的字符编辑距离，transcript_chars 是原转写字符数。可除以非零原长度。只保留数字及最终文本，不另存原转写。 |
| 草稿 | draft_started_at、draft_last_edit_at、draft_span_ms、draft_edit_count、draft_revision_count（内容变短的次数）、draft_char_count。笔记同话题保留，每轮重置次数，换题或刷新清空。默认不存正文。 |
| 服务和播放 | events.csv 包括开始和停止录音、转写成功或失败、页面打开、朗读开始、自然结束、主动停止、取消、失败、接口尝试与状态。take 表示当前录制序号。朗读事件 turn 是被听的 AI 回复轮，下一轮行为的 previous_audio 指向该回复。provider_ms 是模型耗时。tts_model、tts_voice_used 表示配置，实际播放看事件。 |
| 可靠性 | 页面刷新后草稿和未发出的计数可能丢失。事件通过浏览器尽力发送，不保证断网送达。用 chat_opened、resumed 和事件复核。未发送的旧录音不保留。拒谈保留此前已发出的内容，跳过评价。 |

## 上线检查

1. 确认实际批准的告知版本、报酬、录音保存、第三方处理和联系人。正式环境 RETAIN_AUDIO=yes 时 REQUIRE_VOICE 默认 yes，要求录音且能编辑，模拟预览仍可打字。统一使用 nova。ALLOW_NOTE_TEXT 默认 no，只有研究许可范围覆盖、开启该选项并单独自愿勾选时才留 draft_final_text，绝不传给聊天模型。末尾同意只覆盖去标识对话和问卷的研究共享，不含录音、笔记或公开发布许可。
2. 先核对四家服务的实际账号、配额、版本与响应，以及独立的转写和朗读。用虚构材料试完整四题，至少一次重录、主动停止、文字更正。不要用真实被试身份试跑。
3. python manage.py audit 只读汇总启动、完成、录音引用、缺字段、失败和模型分配。不加参数不下载录音。python manage.py audit --verify-files 逐个私有下载，核对文件长度与路径中的 SHA-256，消耗出站流量，不写录音到磁盘。零条数据不能证明通过。导出文件与私有名单禁止提交到 Git 或对外分发。
4. 用实测文件平均字节数乘预计成功发送条数，并给重试与备份留余量。160 人完整流程共 3,200 个录音、640 次评价、8,960 个评价作答。逐人检查，不能用总数掩盖错配。
