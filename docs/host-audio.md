# 主控音频 v1

Studio 从状态快照的 `ai.capture.version >= 1` 识别带会话的录音。开始命令为 `ai.listen {on:true, request_id}`，标识由页面为每次按下生成，可用字母、数字、点、下划线及短横线，最多 96 个字符。松开发送相同标识及 `on:false`，放弃时另加 `cancel:true`。开始回执包含 `accepted`、`session_id` 和 `listening`。识别与回答异步上报。服务端绑定实际 WebSocket 连接，断开即取消该连接发起的会话。旧客户端仍可省略标识。

`ai.capture.mic_available`、`speaker_available` 的空值表示尚未试开。失败后可重试。`ai.asr`、`ai.tts`、`ai.wake` 分别标识引擎。麦克风操作独立于云模型密钥。`hardware.microphone_status` 返回当前输入 和 `sources` 中可选的 ID、名称；`hardware.microphone_select {source}` 接受驱动公布的 ID，并在切换成功后保存。会话进行中切换返回忙。

Studio 的 `ai.voice_stop` 取消当前连接的语音对话或背景唤醒对话并中断播报。音乐及机器人运动各有独立控制。已有的 `ai.stop` 保留其原有急停语义。

`ai.op` 的 `config` 操作返回 `voices` 列表供客户端选择或试听。音色 `local-duck` 复用本地华妍模型，经 ffmpeg 处理后交给主控音频服务播放。试听传入 `{op:"voice_preview", voice_id:"local-duck"}`，保存音色传入 `{op:"config", voice_id:"local-duck"}`。

### 删除云端聊天密钥

在已登录的连接上单独发送 `ai.config {"api_key":"","clear_key":true}`。成功时回执包含 `has_key:false` 和 `api_key:""`。省略密钥、仅传空字符串或回传掩码均保留原密钥。
配置回执包含 `clear_key_presets:true` 时，同一操作还会清除所有预设中与当前聊天密钥相同的值。其他密钥、预设名称、模型、服务地址和语音识别配置保留。旧版 Agent 仅清除当前密钥。

### 云端聊天的本轮回退

`ai.op config` 的可选布尔字段 `cloud_fallback_local` 默认是 `false`。Studio 在 Agent 提供此字段且选中云端模型时显示开关。打开后，打字、按住说话、唤醒后的问句共用同一规则。云端在首段文字前超时、断连、返回 HTTP 408、500、502、503、504，或在事件流中报告 `server_error`、`service_unavailable` 时，Agent 通过本机模型服务的 `/models` 核对配置的 `local_model`，就绪后用同一轮对话向它请求一次。下一轮仍优先使用云端。密钥、模型名、额度和接口配置错误按原错误报告。设置里的模型测试始终测试所选模型。

模型生成的 `ai.delta`、`ai.reply` 和打字回执带有 `turn`、`model` 和 `model_route`。路由值为 `cloud`、`local` 或 `local_fallback`。客户端按连接和轮次合并流式内容、最终事件与命令回执。流在输出文字后中断时，最终事件和回执包含已有文字及 `interrupted:true`。Agent 保留已排队的语音并结束本轮。只有完整的模型回复才能交给技能路由。语音运动指令由 Agent 匹配用户原话，模型生成的技能参数不能直接触发语音运动。ASR、TTS 和音频设备的选择独立于聊天回退。

### 语音运动回执

唤醒或按住说话后，直接说「前进」「捡东西」或「翻个跟头」。可以把唤醒词和动作连着说，例如「小鸭小鸭，前进」。Agent 识别句首配置的唤醒词，再匹配完整动作，并检查驾驶状态及动作是否可用。主控使用 Sherpa 本地识别时，唤醒监听在内存中保留最近约 1.9 秒的音频。切换到对话录音时按帧序号衔接。若动作紧跟唤醒词，Agent 用包含称呼的整句核对指令。即使后半句识别成「前进」，整句「小鸭小鸭不要前进」也不会授权动作。单喊名字时继续等待下一句。J1 播完这句简短提示后，Agent 复查控制权并立即执行。用户只需说一次。提示未能播完、手柄已接管或机器人已卸力时，动作取消。口令「停下」优先停车。若聊天模型选了运动技能，但语音原句未匹配口令，Agent 返回 `ai.reply.data.status = unmatched_command`，动作提交次数为零。

Studio 打字发起的运动仍在同一会话中输入「确认执行」，提议保留 30 秒。拾取和翻滚各提交一次 `robot.do`，回执超时后由用户决定是否发起新动作。

动作期间，支持此功能的 Agent 在快照 `ai.motion` 提供 `action`、`label` 和 `phase`。阶段 `sending` 表示正在提交，`accepted` 表示主控已接收，`running` 表示已观察到目标模型，`forward` 表示正在发送限时前进速度。空闲时该字段为 `null`。客户端也可连接省略该字段的旧版 Agent。

模型动作在新鲜遥测中进入目标策略并返回基础策略后，`ai.reply.data.status` 才是 `completed`。该状态描述模型运行周期。物体是否被拾起需要独立感知。结果不确定时状态为 `unknown`。前进结束并收到速度归零回执时状态为 `stop_acknowledged`。口令「停下」可撤销语音前进，主控已启动的模型动作仍由主控执行。

### 唤醒提示

`ai.capture.wake_enabled` 和 `wake_keyword` 是已保存的设置。`wake_monitoring` 表示主控当前持有唤醒订阅且可检测词。客户端可用它区分“已开启”和“正在等待唤醒”。

支持自适应收音的 Agent 在 `config` 回执中提供布尔字段 `adaptive_speech_threshold`，默认关闭。写入 `true` 后，下次语音唤醒会根据唤醒前的环境底噪判断问句的起止，底噪样本不足时使用原门限。按住说话仍由按下和松开划定录音。客户端只在 Agent 提供此字段时显示和保存开关。

关键词命中后发送事件 `ai.wake {label}`。主控接好问句录音并播放短提示音，随后通过 `ai.wake_ready {session_id, cue}` 通知界面可以提问。`cue` 为 `written` 表示播放端完成写入，实际听感受硬件音量和静音影响。播放不可用或超时时仍然接收问句。快照的 `ai.capture.phase` 在提示音阶段为 `wake_feedback`，可提问时为 `listening`。旧版 Agent 缺少这些字段时，页面仍可使用按住说话。

## robotd 本机接口

`ZELUX_AUDIO_SOCKET` 默认指向 `/run/zelux-audio/audio.sock`。每条 Unix stream 连接承载一个流。开头是一行 UTF-8 JSON，包含 `v:1` 和 `op`。服务端返回一行 `{"ok":true,...}` 或带 `code` 和 `error` 的错误。所有 PCM 样本为有符号 16 位小端序，双声道交错排列。

| 操作 | 请求与数据 |
| --- | --- |
| 订阅 | `{"v":1,"op":"capture"}`。成功回执给出 16000 Hz、1 声道、`s16le`，随后为连续裸 PCM。慢订阅者会丢旧帧。关闭连接取消订阅。 |
| 播放 | `{"v":1,"op":"play","kind":"effect","rate":48000,"channels":2,"format":"s16le"}`。接收首个回执和播放 ID 后，每块先发 4 字节**大端**字节数，再发完整 PCM 帧，单块最多 65536 字节。发送长度 0 后保持连接，等待播放完成回执。提前断开即取消。 |
| 取消播放 | 在新连接发送 `{"v":1,"op":"cancel","id":"…"}`，回执的 `cancelled` 表示是否找到活动请求。 |
| ADC 电平 | `{"v":1,"op":"levels"}` 采集约一秒，回报原始各轨的 RMS 和峰值，用于核对实际输入路由。 |

原始双声道供 Agent 进程内订阅使用。外部消费者断线后重新握手。运动循环不等待音频，保护关机的调用方为整个告别音流程设置 1.5 秒总上限。
