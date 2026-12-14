# Model Plaza · 中转站定价看板

「总览」单独列出站点和重点模型系列。进入「模型报价」后，可以在全部站点查同款报价，也可以选择单站查看分组价。顶部「报价来源」列出快照时间和原始链接。

### 个人比价收录口径

只展示个人能核实的公开报价。重点标准路线只转报上游牌价、额外收费，或未核到可比较折扣的网关，按 `model-plaza/v2/archived-stations.json` 从总览、站点选择和跨站报价一并归档。保留历史快照和官方参考价；不把试用额度、企业协议或站内余额当作现金折扣。恢复某站前先核对同型号、同计费条件及适用账户。

### 筛选模型

- 在「全部站点」中，先按系列浏览，再点具体型号查看报价。收起时显示完整 ID 和去重后的站点数，宽屏还会列出站点名称。系列标题统计匹配的型号和报价条数，一个站点可以有多条分组报价。
- 展开后按站点、计费口径、输入和输出价对齐。每个站点在每种计费口径下先显示按来源顺序匹配的第一档，点「2 档」等按钮查看其他分组或阶梯。不同上下文、时段和端点的价格各自保留。点击站点名查看来源，点「完整对照」核查官方价、缓存费及适用条件。浏览器后退会恢复已打开的型号和档位。
- 同一系列发现多个可识别的版本号时，从新到旧分段。短列表直接显示所有系列，长列表按完整系列加载。搜索只剩一个型号时自动显示报价。系列、版本标题和后缀配色只用于浏览，`claude-fable-5-2`、`claude-fable-5.2`、带前缀的 ID 和 `:batch` 分别对照。
- 默认开启「仅最新版本」。在当前站点范围内，先按厂商、系列和规格比较版本号，再搜索和计数。例如 Fable、Opus、Sonnet、Haiku 各自保留最新版。早期版本不生成结果行，关闭开关即可查看全部版本。无法可靠识别版本的型号保留。
- 「文本对比」「国模精选」「生图」可叠加批量选择。展开「自选系列」后可单独增减，点击「全部」清除系列限制。「文本对比」覆盖 Claude、GPT、Gemini 的重点系列，类型中的「文本」覆盖所有厂商的文本报价。
- 「可跨站对照」只保留至少两个站点提供同一精确型号的报价。同一站的多个分组或端点只算一站。此筛选不改变版本判断，也不合并正式型号。
- 例如 `?view=qianqianye&pick=claude` 查看千千叶 Claude 系列，`?view=models&pick=opus,sonnet&multi=1` 查看多站都有的 Opus 和 Sonnet。加上 `versions=all` 可包含早期版本。原有 `view=compare`、`view=domestic`、`view=image` 链接仍可用。

| 来源 | 展示口径 |
| --- | --- |
| 千千叶 | 已核分组 CNY 快照；价格阶梯及官方参考价保留 |
| 词元枢阁 | New API 公开分组；以站内美元额度列示，不视为人民币实付 |
| RelaxyCode | 公共基础价、上下文档、缓存读写和分时规则；套餐实付及额度另列 |
| PackyAPI | 站方所列官方基准及公开折扣区间；不折算为实际扣费 |
| FlyRouter | 六个重点文本模型，公开分组美元余额价；相同目录与明细价通过核对，保留长上下文档 |
| 硅基流动 | 国内站九个代表文本模型，人民币公开价；保留按北京时间分档和输入长度档位 |

同来源采用原有单位，未知不视为零，不对不同币种或账号渠道做最低价排名。静态快照，不要求 API Key，也不会调用付费接口。源站名称和金额不代表背书。

## 复跑

历史版浏览器回归 `verify.py` 只读本地 `legacy-test-fixture.html`。用 `python assemble.py --legacy-test-fixture legacy-test-fixture.html` 生成测试夹具，不发布该文件。

`index.html` 是发布产物。Git 工作区可进入 `model-plaza/v2/`；Drive 包已经包含 `baseline.html`，Git 下载版可用以下命令恢复原基线：

```sh
git show 1f8b4648ef837fb7ec086de261364ccd2b37ce93:index.html > baseline.html
python assemble.py
node --test test_model_filters.cjs
python -m unittest discover
python verify_personal.py  # Python Playwright；可用 MP_CHROMIUM 指定 Chromium 路径
```

`extra.json` 是最小规范化快照。要刷新新增三家源，先从原站下载相应公开页面和接口到隔离目录：`aisz`、`aisz-status`、`relaxy`、`packages`、`packy`、`packy-api`（分别对应 Token Nexus 的 /api/pricing 和 /api/status、RelaxyCode 的 /zh/pricing 和 /zh/packages、PackyAPI 的 /pricing 和 /api/pricing），再用 `python collect.py 捕获目录`（需 lxml）。该工具不执行计费表达式，只识别验证过的算式子集；上游结构改变或公开表与接口不一致时先人工复核。测试中的数量与价格是这批的验收种子，更新数据后请核换预期。

AIHubMix 仅采集 robots 允许的公开模型页（不请求 `/v1/`），生成独立的 `sources/aihubmix.json`。提前将各模型页按「模型ID.html」存到隔离目录，再运行下面的采集和回归命令。不要把抓取的站点原始 HTML 推送到公共仓库。

```sh
python collect_aihubmix.py /path/to/capture --as-of 'YYYY-MM-DD HH:MM UTC+8' claude-fable-5-2 claude-opus-5-5 gpt-6.2-sol gpt-6.2-astra gemini-4-carbon gemini-4-neon > /tmp/aihubmix.json
# 核对结构、型号及阶梯后再将快照复制至 sources/aihubmix.json
python -m unittest -v test_collect_aihubmix
python assemble.py
python verify.py
```

FlyRouter 扩展只读取公开 `/prices` 与明确列出的 `/models/<ID>`，不读取 robots 禁止的 `/api`。将目录放为 `fly.html`，型号明细存为 `<ID>.html`；同目录的 `si.html` 是硅基流动国内站公开 `/pricing`。以页面标注的口径为准，任何总览/明细输入输出价冲突、币种/单位或档位结构漂移都会停止导入，不改旧快照；藏在划线节点里的原厂基准不会被误作实际公开报价。

```sh
mkdir -p /tmp/relay-normalized
python collect_relay_public.py /path/to/capture 'YYYY-MM-DD HH:MM UTC+8' /tmp/relay-normalized
# 核对快照、清单及时间条件后，再复制两家 JSON 到 sources/
python -m unittest -v test_collect_aihubmix test_collect_relay_public
python assemble.py && python verify.py
```

### 站点统一模板
各站沿用千千叶分组价格表、联动筛选、厂商标识和响应式布局。每行保留源站币种、单位、阶梯、缓存写入与来源。PackyAPI 等仅有官方基准和相对折扣时，不推算实际报价。新站添加 `model-plaza/v2/sources/<站点>.json` 即复用渲染。

### Requesty 与 Novita AI 公开报价
仅处理官网公开页面，不访问控制台或服务 API。采集前检查相应主机 robots。将 Requesty 定价页保存为 `rpolicy.html`，详情页按 `rfable.html`、`rsol.html`、`rneon.html` 命名；将 Novita 详情页保存为 `ndsf.html`、`nglm.html`、`nglmf.html`，确切 URL 见采集器及快照。源 HTML 不提交。Requesty 仅固定 Global 路由，保留上游原始值与政策 5% 栏位；含费金额为估算。Novita 仅 Hosted Serverless 基础价；不继承第三方别名价格。
```sh
cd model-plaza/v2
python collect_requesty_novita.py /path/to/capture 'YYYY-MM-DD HH:MM UTC+8' sources
python -m unittest test_collect_aihubmix test_collect_relay_public test_collect_requesty_novita
python assemble.py && python verify.py
```

在「全部站点」和各分站之间切换时，保留搜索词、已选系列、厂商、类型及版本和跨站条件。手机可横向滑动站点和厂商，或点击右侧箭头展开。点击「重置」仅重置当前站点范围内的筛选。

站点详情共用厂商命名表 `model-plaza/v2/vendors.js`。厂商可多选（同一维度取并集）；换站、返回和刷新保留 URL 中重复的 `vendor` 参数。已选厂商在新站无报价时仍可取消，不自动放宽筛选。源站报价与模型 ID 不改。

各站的厂商标签固定为同一排主流名单；没有匹配报价的未选标签置灰，已选标签可取消。名单之外的报价仍可在「全部」中按模型或厂商搜索。

### 从分站对照同一模型

打开分站后搜索模型，点行内「跨站对照」。例如在 FlyRouter 搜索 `6.2 sol`，可直接核对 `gpt-6.2-sol` 的各站报价。「跳到站点」只定位，不删减其他站的结果。链接保留原站、搜索词、厂商多选和类型，返回分站可继续搜索。

匹配键为规范厂商、快照中的精确 `id`（区分大小写）与文本／生图类型。厂商未标注时只列本站。站点的 `modelId` 保留在适用条件中，不用入口名称、型号前缀或近似拼写扩展匹配。官方价单列，按币种、计量单位和结算口径分区，保留原始分组、阶梯与附加费用，不换汇或排名。

### 当前发布口径

- 只发布可核实的文本 Token 与图像 Token 报价。分组、阶梯、峰谷与缓存等信息作为报价适用条件展示。
- 按张、按次、视频、套餐及仅官方基准／折扣不进活动报价。旧源文件保留历史；生成页面过滤旧记录；PackyAPI 暂为源站入口。
- 生图使用已核验的 OpenRouter Images 公共端点中 `output_modalities=image` 与 `pricing.unit=token` 的组合，仅把已披露数值乘以一百万显示。未公布费项为「—」，不按零计。原文本模型目录里的生图记录从文本表移除，避免把聊天价格当图片价格。
- `python collect_openrouter_images.py <保存端点响应的目录> '<采集时间>'` 将 `or-gem.json` 和 `or-gpt.json` 复算为 `openrouter_images.json`。两个公开端点链接保存在输出记录中；此工作未调用模型、未使用 API Key。
- 在 `model-plaza/v2` 执行 `python -m unittest test_token_scope test_collect_aihubmix test_collect_relay_public test_collect_requesty_novita`，再按上文准备 `baseline.html`，运行 `python assemble.py && python verify.py`。

### Cloudflare AI Gateway · Unified Billing
仅登记三条托管第三方文本型号的公开 Token 扣额；不纳入 Workers AI、BYOK、促销或企业合同。5% 是自助预充值的独立费用，不修改推理单价。Fable、Neon 和 Sol 取 Cloudflare 精确型号卡；Sol 的完整请求长上下文分界另核 OpenAI 官方型号文档。Neon 缓存写入未知。
将官方页面快照保存为 billing.md、fable.md、neon.md、sol.md、sol-official.html 后，在 model-plaza/v2 下运行：
```sh
python collect_cloudflare.py /path/to/public-capture 'YYYY-MM-DDTHH:MM:SS+08:00' /tmp/cloudflare.json
python -m unittest test_collect_cloudflare
# 人工核对后再将快照替换到 sources/cloudflare.json
python assemble.py && python verify.py
```

### Baseten Model APIs

仅采用公开 Model APIs 实时美元价，不采用专用部署、Training 或 Loops。保留站方精确模型 ID，缓存写入未知。按公开定价页及四个 ID 证据页（路径见采集器）依次保存为 `baseten-pricing.html`、`glm54.html`、`glm53.html`、`kimi.html`、`deepseek.html`。DeepSeek 1017 的明细页同时核对标准价和文本输出。原始 HTML 不提交到公共仓库。

```sh
cd model-plaza/v2
python collect_baseten.py /path/to/capture 'YYYY-MM-DDTHH:MM:SS+00:00' /tmp/baseten.json
python -m unittest test_collect_baseten
# 核对后再更新 sources/baseten.json
python assemble.py && python verify.py
```

### Atlas Cloud
只采集公开 On-Demand USD 文本价，从同一型号卡的计算器链接核对原始 ID，读取每百万 Token 的输入、输出和缓存读取。遇到期限定价、币种、折扣或结构不明，保留现有快照，不自动覆盖。上游 SSR 原始页面留在私有复跑材料，不提交公共仓。不同 DeepSeek V4.1 Flash 路由有不同缓存价，不能合并。

```sh
python collect_atlas_cloud.py /path/to/atlas-pricing.html 'YYYY-MM-DDTHH:MM:SS+00:00' /tmp/atlas-cloud.json
python -m unittest test_collect_atlas_cloud
```

### FriendliAI Model APIs

仅登记公开模型明细的 USD / 百万 Token 文本报价。按站方原样保留模型 ID；GLM-5.3 的促销价与常规价并列，截止日未知，不套用到别的模型。Gemma 的缓存读取价未公开。不采集 Dedicated Endpoints、BYOG 或企业合同报价。

```sh
cd model-plaza/v2
python collect_friendli.py /path/to/model-page-captures 'YYYY-MM-DDTHH:MM:SS+08:00' /tmp/friendli-ai.json
python -m unittest test_collect_friendli
```

快照按型号 ID 的最后一段命名（如 `GLM-5.4.html`）。先核对官网费项，再替换 `sources/friendli-ai.json` 并重新运行统一构建与验收。原始页面不提交公共仓。
