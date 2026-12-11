# robotd 策略执行诊断

协议 1.8.0 在既有 Studio IMU 管理状态增加可选 execution 字段，定义唯一维护于
schemas/imu-management.schema.json 的 policyExecution。缺失或 null 表示未知，不代表健康。
robotd 原生 IPC API 42 提供 health.execution，Agent 只转发新鲜结果；断线或陈旧必须清空。
Studio 不推断串口状态、不执行推理、不读取寄存器。

状态 limp / homing / holding / policy / fault 分别表示未初始化、初始化中、保持、策略运行、故障。
这些状态与 IMU ready、标定完成、总线在线是独立维度；healthy 也不等于完成运动验收。
policy_enabled 是实际启用意图，不等于模型文件是否允许加载。

驱动的 armed 仅表示原生参数设置已读回确认，不等于当前力矩开启或持续寄存器监测。
restore_pending 表示保留恢复记录：正常 armed 时亦可为 true；卸力后才恢复。
required_* 是所需参数，不是未经读回的实测值。速度单位为 steps/s/count。
battery_raw_v 为总线反馈电压，battery_age_ms 为采样年龄；null 不可当作零电压。

这是向后兼容的可选字段扩展，不新增控制命令，不因对端次版本不同拒绝已有功能。
需要显示新诊断时更新 robotd + Agent + Studio；旧 robotd 不提供该字段时展示未知。

## HD1910 起身请求和行走交接

robotd IPC API 49 增加 `robot.standUp {}`。网页 Start 与「站起来」使用同一入口。Agent 在持续连接上发起请求，控制器在驾驶会话空闲时将它交给这条连接，其他连接已持有会话时会拒绝请求。回执包含控制器分配的 `request_id`。随后从新鲜的 `robot.health.execution.ground_recovery` 获取该次请求的进展。同一会话在起身或站立待命期间重复请求会得到同一编号。

| 字段 | 含义 |
| --- | --- |
| `phase` | `idle` 空闲、`assessing` 判断姿态、`recovering` 正在起身、`confirming` 确认站稳、`standing` 站立待命、`failed` 本次请求失败。 |
| `posture`、`reason` | `posture` 是控制器识别到的起始姿态。`reason` 说明本次失败或当前无法开始行走的原因。两者均可为 `null`。 |
| `walk_ready` | 当前请求已满足交接到行走的条件。界面还要核对本次请求编号、连接和状态新鲜度。 |
| `policy_active` | 控制器在本轮执行起身或待命用的零速度策略。普通摇杆仍须完成显式驾驶交接。 |

只有操作者再按「开始走」时，才发送 `robot.enable {"on":true,"stand_request_id":…}`。控制器在交接时再次核对请求及传感器反馈。待命期间运行零速度平衡策略时，驾驶输入仍被锁住。断开连接、失去站姿或发生故障后，网页撤销就绪状态。旧版的 `robot.init` 仍用于关节回中。
