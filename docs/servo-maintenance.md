# 舵机维护与中位校准

Studio 接管总线后从 `servos.maintenance` 读取设备提供的维护档案。按 `joints` 中的物理 ID 和名称显示关节，按 `capabilities` 启用操作，使用档案声明的位置范围和单位。一个协议适配器可以识别多种机械布局。机械模型用可选的 `layout_id` 标识，寄存器编辑器用可选的 `register_map` 标识。请参阅[维护档案 Schema](../schemas/servo-maintenance.schema.json)。

1. Studio 发送 `servo.center_plan`，可指定 `ids`。Agent 让设备逐颗预检，将 `plan_id`、`unit`、`target` 和 `rows` 返回给调用方。每行包含 `id`、`pos`、`raw_pos`、`offset`、`planned_offset`、`target` 和 `torque`。显示使用 `pos`。原始反馈 `raw_pos` 交给设备核对。
2. 用户确认后，Studio 将本次的 `plan_id`、已预览的 `ids` 和 `confirm: true` 一起发给 `servo.center`。计划属于当前维护会话，一次确认消耗一个计划。重新预览、交还总线或目标关节变化时，需要重新确认。位置容差由设备适配器定义。
3. Agent 在持久化校准备份前复核整批计划。总线所有者在每次写入前再次核实位置、偏移、扭矩及设备条件，并回读写入结果。`servo.center_undo` 使用保存在设备上的备份恢复偏移。新备份保存维护档案和关节映射。

在真机上，robotd API 47 通过现有维护会话提供两条只读命令。`center_profile` 返回档案，`center_preview` 返回一颗舵机的计划。两者沿用会话结果中的 `data` 字节数组，内容为 UTF-8 JSON。复核原计划时，`center_preview` 同时接收 `expected_position` 和 `expected_offset`。写入仍使用原有的 `set_offset`。支持该命令的旧客户端可继续显式确认，新 Agent 会在写入前获取整批设备预检。

设备缺少中位能力时，Studio 显示原因并保留交还入口。合并不同型号和离线关节的全量预览可能失败，调用方可按 ID 预览需要维护的关节。机型相关的姿势、三维关节映射和寄存器编辑器只对相应档案开放。
