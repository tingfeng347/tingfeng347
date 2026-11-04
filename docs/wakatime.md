# WakaTime 更新维护

`Waka Readme` 每日自动更新 README 的 `waka` 区块，也可手动触发。

2026-11-03 的运行 41732521944 在读取最近七天统计时返回 HTTP 403：
WakaTime 的 API Key 仅允许插件上传活动，读取统计需要 OAuth token。
因此 README 停留在 2026-10-31；这次故障发生在生成阶段，尚未进入发布步骤。

恢复步骤：

1. 登录 <https://wakatime.com/oauth>，获取具有 `read_stats` 权限的个人 OAuth token。
2. 在仓库 Settings → Secrets and variables → Actions 中更新 `WAKATIME_API_KEY`。
   名称保持不变，值改为 OAuth token；编辑器上传活动仍使用原 API Key。
3. 手动运行 `Waka Readme`，确认认证检查、统计生成、发布校验全部成功。
4. 核对远程 README 的 `Last Updated on` 已刷新，语言、编辑器和操作系统统计存在。

官方兼容说明：<https://wakatime.com/developers#authentication>。
个人 OAuth token 可以替换原 API Key，包括上游 Action 使用的 `api_key` 参数。

工作流在耗时的 GitHub 数据收集前检查 WakaTime 读权限。401/403 立即给出迁移提示；
服务错误和网络错误单独报告，不输出凭据或响应正文。202 表示统计正在计算，允许继续。

本地验证：`python3 -m unittest discover -s tests -p 'test_wakatime_auth.py' -v`，
以及 `node tests/test_waka_publish.cjs`。替身测试不能证明远程 Secret 已更新；
恢复以真实工作流和远程 README 为准。
