<p align="center"><img src="site/assets/soak-mark.svg" alt="Soak：重复运行智能体并检查结果" width="420"></p>

# Soak

[English](README.md) · [官方网站](https://stancsz.github.io/soak/) · [市场定位与成熟度](docs/market-position.md) · [未发表研究草稿（PDF）](paper/main.pdf) · [LaTeX 源文件](paper/main.tex) · [产品与研究价值](#产品与研究价值)

智能体工作流通过一次快速检查后，仍可能在后续运行中失败、丢失证据或逐渐变慢。Soak 让智能体框架工程师在有明确上限的任务上重复运行，并独立核对每次记录的结果，再判断工作流是否满足设定门槛。内置适配器使用合成数据，不会测试真实模型。

## 运行示例

需要 Python 3.11 或更高版本；运行时不依赖第三方软件包。

**调用者和请求：** 请 Codex：“运行 Soak 的合成示例。报告尝试次数、失败次数，以及保存的证据是否通过核验。”

**调用方式：** 在仓库根目录运行以下命令。

```sh
python -m soak.cli examples/synthetic.json --output runs/example
python -m soak.cli verify runs/example
```

**预期结果：** `summary.json` 报告 4 次运行、0 次失败；核验器报告 `verified: true`、核对 4 条事件，并显示 `authenticity: unattested`。这只检查 Soak 的命令行流程和记账逻辑；适配器使用合成数据，不会测试真实模型。

输出目录必须尚不存在。每次迭代后都会刷新 `events.jsonl`，`summary.json` 则保存最终计数。退出码：0 表示验收门槛通过，1 表示验收失败或没有运行，2 表示配置或文件系统错误。捕获到键盘中断时会写入失败摘要；强制终止或文件系统故障仍可能留下不完整运行记录。清单会记录配置和框架实现的哈希值。

运行 `python -m soak.cli verify runs/example`，即可独立核对保存的事件顺序、摘要计数、延迟和配置门槛。只要证据内部一致，即使工作负载确实失败，核验也会以 0 退出；证据缺失或互相矛盾时退出码为 2。清单不会保存适配器命令参数，避免意外将命令行中的凭据复制到运行记录。配置哈希覆盖其余运行设置和用例。如需精确重放，请安全保存原始配置。未签名的运行会显示 `authenticity: unattested`；这只检查内部一致性，不证明可写文件的来源。

如需认证证据，请从密钥管理器取得至少 32 个随机字节，并将其作为环境变量同时注入运行器和核验器。JSON 配置中只填写变量名，例如 `"integrity_key_env": "SOAK_RUN_HMAC_KEY"`；不要把密钥写入配置或运行目录。Soak 会对清单、事件日志和摘要的原始字节计算 HMAC-SHA256 签名。使用 `python -m soak.cli verify runs/example --require-authenticity` 核验签名运行。普通核验也会自动验证已签名的运行；严格模式还会拒绝未签名运行。真实测试预检要求密钥可用且至少有 32 个 UTF-8 字节。认证只能证明这些文件与外部密钥持有人签发的内容一致；不能证明适配器的判断正确，也不能防护密钥泄露或执行服务商费用上限。请在 Soak 之外保管密钥，并管理其轮换和后续核验所需的访问权限。

## 测试智能体框架和模型

实现一个适配器可执行程序：从标准输入读取一个 JSON 用例，并向标准输出写入一个 JSON 对象，例如 `{"passed": true, "detail": "可选说明"}`。适配器负责调用真实框架和模型、评估结果并返回布尔值。诊断信息写到标准错误；Soak 不会保存标准输出或标准错误。用例 ID 必须唯一。将 `command` 设为参数数组，而不是 shell 命令；命令会从当前工作目录启动。每次迭代都会启动一个新进程。若要测试持久会话或内存泄漏，适配器必须连接到单独管理的持久化框架。

在 JSON 中设置运行时长、每次迭代的超时、间隔时间以及可选的 `max_runs`。迭代按顺序执行。`duration_seconds` 用于停止启动新任务；可选的 `drain_seconds` 会为最后一个迭代提供有限的完成时间。每次迭代的超时仍然有效。清理过程会增加少量开销。根据操作系统不同，超时后子进程可能继续存活，因此适配器必须管理自己的子进程。框架不会执行模型费用或 token 预算限制；请使用服务商侧限额，并明确设置测试预算。配置、用例或适配器详情中不要放入凭据。事件和摘要可能包含用例 ID 与适配器详情，请妥善保存。

开始真实目标测试前，运行 `python -m soak.cli preflight CONFIG.json`。此命令会检查服务商、框架、模型 ID 和版本、请求与时长上限、有证据引用的服务商或网关费用上限，以及外部回执密钥是否可用。它不会发起任何服务商调用。预检通过时，只能说明费用上限由操作者声明，尚未核实。开始运行前，必须通过权威配置独立确认该限额确实生效。目前随仓库提供的 clinic 真实测试配置缺少目标身份、费用上限和回执密钥，因此会预检失败。

运行通过只表示适配器对每个已完成迭代报告了成功。请为实际工作流设计用例和检查，单独记录模型、框架版本和环境，并比较延迟与失败模式。详见[Soak 测试技能](skills/soak-testing/SKILL.md)。

## 模型端点示例

`examples/model_adapter.py` 使用标准库调用兼容 OpenAI 的聊天端点。通过环境变量设置 `SOAK_BASE_URL`（包含 `/v1`）、`SOAK_MODEL`，并可选设置 `SOAK_API_KEY`，然后运行：

```sh
cp examples/model.json CONFIG.json
python -m soak.cli preflight CONFIG.json
python -m soak.cli CONFIG.json --output runs/model-smoke
python -m soak.cli verify runs/model-smoke --require-authenticity
```

此示例尚不能直接用于真实服务，预检会提示缺少目标、费用上限和回执密钥字段；请先复制为私有 `CONFIG.json` 并补齐。`integrity_key_env` 只填写密钥管理器环境变量的名称，不要将密钥写入配置。只有预检返回 `ready: true`，且已通过权威设置确认费用上限确实生效，才可对真实端点运行。字段补齐后，此配置最多在 60 秒内发起 5 个请求。检查逻辑只确认预期标记是否出现；如需有效验收，请替换用例和评估方式。端点可以是模型服务或提供此协议的智能体框架。若要测试命令行框架，请实现上文相同的 JSON 适配器协议。单独测试模型端点不会覆盖智能体工具、持久状态或恢复行为。

## 验收门槛

可选的 `gates` 配置支持 `min_iterations`、`min_elapsed_seconds`、`max_failure_rate`（0 至 1）和 `max_p95_seconds`。未配置失败率门槛时，默认不容许失败。真实 soak 测试应明确设置最低暴露量；短暂冒烟测试只能证明实际观察到的范围。摘要包括失败率、最近秩法 p95 迭代延迟和门槛违反情况。详见[设计和剩余验收工作](docs/DESIGN.md)。

## 自测和真实工件

```sh
python scripts/self_soak.py --duration 60 --output runs/self-soak
```

此脚本会注入通过、评估失败、JSON 格式错误、输出过多和超时等情况。注入的运行本身应失败；只有当分类和计数一致时，自测回执才算通过。它不能证明真实模型或多小时运行的可靠性。

如需在多个新适配器进程间确定性地测试重试恢复，请运行 `python scripts/recovery_soak.py --output runs/recovery-soak`。此脚本对 100 个本地任务进行测试，按固定种子注入 0 到 2 次临时故障，并检查重试上限、共享任务状态和结果仅提交一次。它只测试本地恢复记账，不测试真实智能体或工具服务。

如需测试重试耗尽和确定性重复，请运行 `python scripts/recovery_soak.py --fault-mode permanent --output runs/recovery-exhaustion-a --repeat-output runs/recovery-exhaustion-b`。每个合成任务都必须在初始尝试和两次重试后停止，只记录一次终止失败，并与第二次运行一致。运行证据门槛允许出现预期任务失败。实验通过只表示失败记账正确，不代表工作负载成功。

适配器标准输出和标准错误的上限均由 `output_limit_bytes` 控制（默认 65536 字节）。输出超限会导致迭代失败。超时清理针对 POSIX 进程组或仍在运行的 Windows 父进程树；若 Windows 父进程已退出，其子进程可能无法被清理。适配器必须管理自己的持久化服务。精确 p95 存储目前会随迭代次数增长。

如需真实工件回归测试，请参见 [clinic 测试对象](docs/clinic-subject.md)。设置 `SOAK_SUBJECT_ROOT` 并运行所提供的 clinic 配置。此检查会核对现有源文件和 PDF 文件头；不会渲染 PDF、评估视觉设计、核实研究结论或重新生成产品。缺失文件或超出测试对象根目录的路径会导致适配器失败。

## 隔离的生成与验证试验

运行 `python -m soak.trial examples/clinic-trial.json --output runs/clinic-trial` 可开展一次全新的合成 clinic 试验；运行 `python -m soak.cli examples/clinic-workflow.json --output runs/clinic-workflow` 则会进行 3 次隔离迭代。回执会分别记录生成和验证阶段、版本标签以及源文件/工件指纹；缺少验证时会标为未核实。详见[配置、失败和替换为真实框架](docs/isolated-trials.md)。

## 安装框架

在仓库检出目录中运行 `python -m pip install .`，即可安装独立框架包和 `soak`、`soak-trial` 命令。Python API 为 `soak.runner.run(config, output)` 或 `soak.trial.run_trial(config_path, output_path)`。在仓库外运行时，请为自己信任的适配器命令提供绝对路径。内置示例命令使用相对仓库路径；运行时必须将工作目录设为仓库根目录，或改用绝对适配器路径。仓库示例和特定测试对象生成器仍保留在源代码检出目录中；`{repo}` 指框架包的父目录，供基于仓库的示例使用，不适用于任意已安装项目。

智能体技能是单独的源文件 `skills/soak-testing/SKILL.md`；安装框架不会安装或修改宿主环境中的技能。当前真实智能体源试验用法见 [clinic 命令行指南](docs/real-agent-clinic.md)。完整视觉工作流和 Northstar 技能更改仍属于其他验收工作。

## 渲染和检查双语演示

运行 `python -m soak.trial examples/clinic-render.json --output runs/clinic-render`，使用本机安装的 Marp 和 Poppler 渲染保留的合成智能体草稿。缺少依赖时会生成明确的失败回执。系统会将每页栅格化；机械检查通过后，仍需由审阅者查看实际页面，视觉审查状态才会从未核实变更。详见[渲染指南](docs/rendered-clinic-trials.md)和[范围限定的验证回执](docs/rendered-clinic-validation.json)。这是对保留源文件的渲染试验，不是重新生成智能体内容或生成 UI 样稿。

## 全新的集成 clinic 试验

运行 `python -m soak.trial examples/clinic-integrated.json --output runs/clinic-integrated`，可在一个隔离工作区中执行全新的授权合成源生成、源文件验证、双语 PDF 渲染和机械验证。需要设置本机 Codex 可执行文件环境变量，并安装[集成指南](docs/integrated-clinic-trials.md)所列的本地渲染依赖。各阶段失败时会保留对应回执；原始源文件哈希和样式衍生文件会分别检查。[范围限定的验收记录](docs/integrated-clinic-validation.json)包含一次真实集成试验及对全部 18 页的审查。这不能证明耐久性或 UI 演示已达到完成质量。

## 产品与研究价值

产品价值是提供一个精简且可检查的重复运行流程，持久保存事件记录，并为暴露量和延迟设置明确门槛。

- **有界运行：** 明确设置时长、每次迭代超时、间隔、排空窗口和最大运行次数。
- **可检查的证据：** 事件日志和摘要保留结果与门槛违反情况。
- **如实验收：** 通过表示配置的适配器报告已完成迭代成功。
- **不夸大耐久性：** 对 18 页 clinic 的一次有界测试，不是耐久性或可靠性研究。

[未发表研究草稿（PDF）](paper/main.pdf) · [LaTeX 源文件](paper/main.tex)。尚未提交 arXiv，也没有 arXiv 编号。

## 反馈

请在 [Soak 问题跟踪板](https://github.com/stancsz/soak/issues)报告缺陷或提出改进建议。请提供 Soak 版本或提交号、命令、操作系统和 Python 版本、脱敏配置及核验器输出。分享日志前，请移除凭据、私人用例内容和敏感适配器详情。
