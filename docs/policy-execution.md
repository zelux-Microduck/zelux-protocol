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
