# 主控 Wi-Fi 配置

已登录的 Studio 通过 WebSocket 发送以下命令。前端调用 `sys.op` 时由 Link 展开为相应的命令名。

| 命令 | 参数 | 结果 |
| --- | --- | --- |
| `sys.wifi_status` | 无 | 读取当前连接和试连状态，新页面可以接续 |
| `sys.wifi_scan` | 无 | 状态及 `networks` 列表，包含 `ssid`、百分比 `signal`、`security` |
| `sys.wifi_connect` | `ssid`、`password`、`confirm:true` | 主控确认已卸力、策略关闭且退出维护后，提交一次试连 |
| `sys.wifi_keep` | `trial` | 核对试连编号、目标 SSID 和 IPv4 后，持久化连接 |
| `sys.wifi_revert` | `trial` | 主动取消此次试连，恢复原配置 |

仅在 `can_connect:true` 时允许试连。扫描结果的 `PSK` 代表可输入 WPA/WPA2 个人网络密码。SSID 为 1–32 字节，密码为 8–63 字节或 64 位十六进制密钥。密码只在提交请求时传递，不回显、不写日志。HTTP 部署请使用可信局域网。

状态中的 `ssid`、`ip` 表示当前连接，`target` 为试连目标，`trial` 为 32 位十六进制操作编号，`remaining_s` 为当前阶段剩余秒数，`message` 为结果说明。
`phase` 从 `idle` 进入 `starting` 和 `connecting`，此时只表示已受理。35 秒内连上目标并取得地址后进入 `confirm`。120 秒内保留成功才进入 `saved`，主动撤销、超时或连接失败后进入 `reverted`。未能恢复原配置时为 `failed`。计时由主控负责，浏览器重连只查询状态，不重发密码或试连命令。
