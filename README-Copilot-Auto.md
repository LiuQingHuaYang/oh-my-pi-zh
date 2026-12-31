# GitHub Copilot Auto · 原生选模实验版（OMP 19.9.0 / 19.9.1）

在 OMP v19.9.0 和 v19.9.1 中文补丁上增加 Copilot 原生 Auto。可独立构建使用，无需替换已安装的 OMP，也不需要单独的 SDK、登录程序或手动令牌。

1. 构建完成后，在上游 OMP 源码目录打开 PowerShell，运行 `& '.\packages\coding-agent\binaries\omp-windows-x64.exe'`。本分支只提供源码补丁，不包含预览二进制。
2. 如果已经用 OMP 登录 GitHub Copilot，直接输入 `/model github-copilot/auto`。也可以在 `/model` 的 GitHub Copilot 分组选择「Auto · Copilot 自动选模（实验）」。
3. 和使用普通模型一样发送消息。若之前没有给 OMP 登录过，走原有的 `/login`，选择 GitHub Copilot 即可。不要分享验证码或令牌。

如需切回原版，关闭预览程序后使用原来的 omp。如果以前的会话记住了 Auto，先在预览版用 `/model` 选择一个具体模型。

## 工作方式与限制

- 输入的 auto 是选择器标识，不是固定模型。参考 [VS Code 的 Auto V2 实现](https://github.com/microsoft/vscode/blob/main/extensions/copilot/src/platform/endpoint/node/autoV2Fetcher.ts) 和 [会话路由](https://github.com/microsoft/vscode/blob/main/extensions/copilot/src/platform/endpoint/node/automodeService.ts)，用当前 OMP 的 GitHub Copilot 凭据向相应的 GitHub 云端 /auto 发送最近一条用户文字和是否包含图片的标记，不指定固定模型或档位。由服务端选择模型。选择器本身不会发聊天消息。
- 服务返回可用模型和短期会话凭据后，按该模型在当前 OMP 列表中的协议正常发送对话（包括常规上下文、工具定义等），不使用独立 SDK。会话在当前进程内按账号、地址与对话隔离复用。同一个会话不一定每轮都重新选模。OMP 本身的标题、摘要等辅助任务也可能发起推理。真实请求可能消耗 Copilot 额度。
- Auto 路径以 OMP 自身身份发请求，不冒用编辑器身份，不会在遭拒后更换身份。仅支持标准 GitHub Copilot 云端；自定义代理基址和企业自建域名不在预览范围。开启 PI_REQ_DEBUG 时会拒绝 Auto，以防保存服务端会话凭据。
- 这是基于公开客户端源码的实验实现，不是 GitHub 对第三方 OMP 的接口承诺。若 /auto 返回 401，说明当前凭据未被接受；403 或 404 表示该账号或客户端可能没有开放此能力。若选择的模型不在当前可用列表、会话无效或模型不支持所需能力，会明确报错，不用固定模型代替 Auto。请改选一个具体模型。
- 当选模连接在收到 HTTP 响应前被重置或意外断开时，程序在原来的 10 秒时限内最多重连一次。仅重试选模，不因此重发聊天；服务器拒绝、跳转、证书错误和主动取消时不重连。
- 已在 Windows 终端验证新版程序可选中 Auto。相同源码的原生请求链曾用现有 OMP 登录完成一次真实选模和回复验证；这不保证所有账号或网络都能成功。反馈问题只需要错误提示与 HTTP 状态，不要发送凭据、验证码、请求头或完整调试日志。

- 选择 Auto 后，底部状态仍显示 Auto。每次完成的新回复下会显示「Auto 选中模型：…」，取自 GitHub 的选模结果。该记录随会话保存。未记录选模来源的旧回复和直接选择具体模型的回复不显示标签。

- 选择 Auto 后，输入 /effort 可选择 default、low、medium、high，也可直接输入 /effort high。默认不覆盖所选模型的推理档。只有 GitHub 当前模型列表确认支持该档、且当前接口能原样发送时，才会请求这档。否则继续用原模型默认档，回复会显示所选档位未应用。已发送的档位标为「已请求」，不代表服务公开了实际推理量。不会按档位更换所选模型，也不会自动降档重试。

## 从源码重建

仅对以下两个官方版本启用：

- v19.9.0（b07ddb6ca52430f54152e66b4212a3b8d524171b）
- v19.9.1（a1f4b2567db4f911da9f62486a7c2030d35055d2）

对干净的上游工作副本运行本分支的 `python patch_omp_zh_v3.py <上游目录>`，按项目锁定的 Bun 1.5.0 及原有原生模块构建要求准备依赖。中文补丁后会应用 features/copilot-auto-v19.9.0.patch。未列出的版本会跳过此功能，同版本但提交或改动不匹配会中止。两个打包入口沿用同一补丁步骤。

- 路由测试：`bun test packages/ai/test/github-copilot-auto.test.ts`
- Windows 编译：`bun scripts/ci-release-build-binaries.ts --targets win32-x64`
- 此预览不包含 SDK 启动器、额外账号或另行下载的模型。
