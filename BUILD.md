# 离线构建与核对 · Offline reproduction

[简体中文](README.md) · [English](README.en.md)

从华硕 4001 解压出的 CAP 开始。在仓库根目录运行，只写入新建的临时目录。第一步生成开发用中间文件，第二步生成 V2.2。中间文件不用于刷写。保留所有 Python 断言。仅在最后的逐字节比较通过后，才认为与发布版相同。

Start with the extracted ASUS 4001 CAP. Run from the repository root. Keep Python assertions enabled. The first stage creates an intermediate research image. Only the final, byte-matched V2.2 CAP is intended for Flashback. No device is accessed. Tested with Python 3.12 on Linux and its liblzma. Other compressors can produce different bytes.

```sh
set -eu
stock=/absolute/path/to/stock.cap
work=$(mktemp -d)
python3 verification/build.py "$stock" "$work/base"
python3 verification/make22.py "$work/base/candidate.offline" "$work/final"
cmp X99WSI.CAP "$work/final/X99WSI.CAP"
sha256sum -c SHA256SUMS
```

`verification/policy.s` 描述通道选择逻辑，`build.py` 包含对应机器码。`make22.py` 更新 SLOT 菜单的选项、显示顺序与英文版本标识。[审计结果](verification/evidence/audit.json) 中的比较基准是中间版 V2.0，而非原版。签名头保持原样，不能用它证明华硕认证了修改内容。

`verification/policy.s` documents the lane policy implemented in `build.py`. The final stage updates options, ordering and English labels. The [audit](verification/evidence/audit.json) compares V2.2 with the intermediate V2.0 build. The unchanged capsule header does not authenticate the modified contents.

[模拟矩阵 / Simulation matrix](verification/evidence/matrix22.csv) · [旧版迁移 / Migration](verification/evidence/upgrade.csv). These are simulated inputs and results, not a physical slot qualification list. The optional analysis scripts also need UEFIExtract NE A78, IFRExtractor 1.6.1 and Unicorn 2.1.4.
