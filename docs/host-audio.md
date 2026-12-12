# 主控音频 v1

Studio 从状态快照的 `ai.capture.version >= 1` 识别带会话的录音。开始命令为 `ai.listen {on:true, request_id}`，标识由页面为每次按下生成，可用字母、数字、点、下划线及短横线，最多 96 个字符。松开发送相同标识及 `on:false`，放弃时另加 `cancel:true`。开始回执包含 `accepted`、`session_id` 和 `listening`。识别与回答异步上报。服务端绑定实际 WebSocket 连接，断开即取消该连接发起的会话。旧客户端仍可省略标识。

`ai.capture.mic_available`、`speaker_available` 的空值表示尚未试开。失败后可重试。`ai.asr`、`ai.tts`、`ai.wake` 分别标识引擎。麦克风操作独立于云模型密钥。`hardware.microphone_status` 返回当前输入 和 `sources` 中可选的 ID、名称；`hardware.microphone_select {source}` 接受驱动公布的 ID，并在切换成功后保存。会话进行中切换返回忙。

Studio 的 `ai.voice_stop` 取消当前连接的语音对话或背景唤醒对话并中断播报。音乐及机器人运动各有独立控制。已有的 `ai.stop` 保留其原有急停语义。

`ai.op` 的 `config` 操作返回 `voices` 列表供客户端选择或试听。音色 `local-duck` 复用本地华妍模型，经 ffmpeg 处理后交给主控音频服务播放。试听传入 `{op:"voice_preview", voice_id:"local-duck"}`，保存音色传入 `{op:"config", voice_id:"local-duck"}`。

### 云端聊天的本轮回退

`ai.op config` 的可选布尔字段 `cloud_fallback_local` 默认是 `false`。Studio 在 Agent 提供此字段且选中云端模型时显示开关。打开后，打字、按住说话、唤醒后的问句共用同一规则。云端在首段文字前超时、断连、返回 HTTP 408、500、502、503、504，或在事件流中报告 `server_error`、`service_unavailable` 时，Agent 通过本机模型服务的 `/models` 核对配置的 `local_model`，就绪后用同一轮对话向它请求一次。下一轮仍优先使用云端。密钥、模型名、额度和接口配置错误按原错误报告。设置里的模型测试始终测试所选模型。

模型生成的 `ai.delta`、`ai.reply` 和打字回执带有 `turn`、`model` 和 `model_route`。路由值为 `cloud`、`local` 或 `local_fallback`。客户端按连接和轮次合并流式内容、最终事件与命令回执。流在输出文字后中断时，最终事件和回执包含已有文字及 `interrupted:true`。Agent 保留已排队的语音并结束本轮。只有完整的模型回复才能交给技能路由，运动技能沿用原有确认流程。ASR、TTS 和音频设备的选择独立于聊天回退。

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
