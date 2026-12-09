# Model Plaza · 中转站定价看板

- 千千叶：沿用已审的分组人民币报价、条件阶梯和官方参考，不把站内额度兑换当汇率。
- OpenRouter：公开目录的美元基础文本单价。只展示有输入/输出单价的文本路由；不纳入媒体、缓存写入、工具调用或促销成本。“—”不代表免费。
- 跨站对照：同厂商、同模型 ID 精确匹配；千千叶不同分组分行显示，不默认汇率、不排最低价。模型 ID 相同不保证路由、隐私或服务等级相同。
- Muteki：当前公开页面／报价入口未能访问，暂未接入。

## 运行和复查

`index.html` 是自包含的发布入口，不需要后端、账号或 API Key。通过 HTTPS 或本地静态服务打开。

开发文件在 `model-plaza/`。在该目录执行：

```sh
# Git checkout 模式：准备原版千千叶基线（Drive 源码包已带 baseline.html）
git show 9b95208879b837adc927c551a3cfc358fd937e23:index.html > baseline.html
python build.py
python verify.py  # 需 Python Playwright 与 Chromium；可用 MP_CHROMIUM 指定浏览器
```

`openrouter-public.json` 只保留公共目录的模型 ID、显示名、文本模态与报价字段，含明确快照时间；
扩展其他源时应保存原站口径、币种、单位、时间和条件，不要把不同路由当作相同报价。刷新快照后先复查未知/零价、分组、长上下文和条件计价，再发布。
