# Nebius Token Factory source
Public model pages, Base flavor only, in USD per million tokens. Last checked at 09:00 Beijing (2026-12-11). This is posted pricing, not account settlement. Fast, dedicated and per-minute capacity are not compared.
- https://nebius.com/models/zai-org/GLM-5.4
- https://nebius.com/models/moonshotai/Kimi-K3.1-Pro
- https://nebius.com/models/deepseek-ai/DeepSeek-V4.1-Flash-1017
- https://docs.tokenfactory.nebius.com/model-deprecations-december-2026.md

Place the public documents locally as glm.html, kimi.html, ds.html and dep.md, respectively. Then run:
```sh
python collect_nebius.py CAPTURE_DIRECTORY '2026-12-11 09:00 CST' sources/nebius.json
python -m unittest discover -q
python assemble.py
MP_CHROMIUM=/path/to/chromium python verify.py
cp index.html ../../index.html
```
The assembler expects the project's fixed architecture baseline (root index.html from commit 1f8b4648ef837fb7ec086de261364ccd2b37ce93) as v2/baseline.html, not a copy of the latest generated output. A changed or missing visible price block or December deprecation notice fails closed; review notices and frontend markup before adapting a future collector. Do not use the old generated file as input for this collector. No model invocation or account is needed.
