# ASUS X99-WS/IPMI · PCIe 拆分 BIOS

**简体中文** · [English](README.en.md) · [刷写与恢复](#用-usb-bios-flashback-刷写) · [BMC 项目](https://github.com/DeakeyTan/ASUS-X99-WS-IPMI-Mod-BMC)

**4001 · 社区版 V2.2**　|　仅适用 **ASUS X99-WS/IPMI**　|　建议使用 40 条 PCIe 通道的 CPU

让同一条 PCIe 插槽能接两块独立的 NVMe SSD。装好支持拆分的无源双盘转接卡，在 BIOS 里选对槽位，两块盘就有机会各用一组 x4 通道。保留默认的 `Auto` 也可以继续使用原来的显卡或网卡。只需要浏览器远程控制的用户，请看上面的 BMC 项目，两种固件可以独立使用。

> [!WARNING]
> 这是非官方修改版，未经华硕重新签名。错误型号、断电或更新失败可能导致无法开机。USB BIOS Flashback 让你可以在无法进入 BIOS 时尝试恢复，但无法保证救回所有故障。请先备好原版及恢复 U 盘，再决定是否刷入。不要用于 X99-E WS、X99-WS/IPMI 以外的型号或 BMC 升级页面。

## 下载与校验

| 文件 | 用途 |
|---|---|
| [X99WSI.CAP](https://github.com/DeakeyTan/ASUS-X99-WS-IPMI-Mod-Bios/raw/refs/heads/main/X99WSI.CAP) | 唯一刷写文件，16,779,264 字节。也可打开 [仓库文件](X99WSI.CAP) 选择 Download raw file |
| [SHA256SUMS](SHA256SUMS) | 修改版 SHA-256 校验值 |
| [华硕原版 4001 压缩包](https://dlcdnets.asus.com/pub/ASUS/mb/Socket2011-R3/X99-WS_IPMI/BIOS/X99-WS-ASUS-IPMI-4001.zip?model=X99-WS/IPMI) · [支持页](https://www.asus.com/ca-en/supportonly/x99wsipmi/helpdesk_bios/) | 恢复用。解压后的原版 CAP 和修改版分别保管 |

在文件所在目录执行 `shasum -a 256 X99WSI.CAP`（macOS）、`sha256sum X99WSI.CAP`（Linux）或 `Get-FileHash .\X99WSI.CAP -Algorithm SHA256`（Windows PowerShell）。核对全部 64 位，任何一位不同都不要刷。请勿将网页、ZIP、其他版本的 CAP 或 SPI 裸备份改名后使用。

- 修改版 V2.2　`ff97a31c808132d09dcdcdb55e2a40b4569ead9de03337342e735b0b3d1a0bdf`
- 本项目使用的原厂 4001 解压后 CAP　`69807432f9fb1f77a9ee4cae5accdca465382a2a941035458afe7a8a0693f6e5`

## 新增了什么

切到英文 Advanced Mode，打开 **Advanced → PCIe Bifurcation**。使用主板印刷的插槽编号。斜线左右分别代表第一条和第二条槽，`x4x4` 代表同一条槽的两组独立 x4。修改版让初始化程序保留这些选择，并沿用主板原有的通道共享和 CPU 限制。没有增加 PCIe 通道，也没有增加超频、电压或密码菜单。

| BIOS 菜单行 | 可选值 |
|---|---|
| SLOT 1 / SLOT 2 | Auto、x8 / x8、x4x4 / x8、x8 / x4x4、x4x4 / x4x4 |
| SLOT 3 / SLOT 4 | Auto、x8 / x8、x4x4 / x8、x8 / x4x4、x4x4 / x4x4 |
| SLOT 5 | Auto、x4x4 |

**例一**　SLOT 1 装双盘卡，SLOT 2 装 x8 网卡，第一行选 `x4x4 / x8`。SLOT 3 装显卡，SLOT 4 装双盘卡，第二行选 `x8 / x4x4`。只改要用的行。

**例二**　SLOT 5 装双盘卡，第三行选 `x4x4`，前两行保留 Auto。若 SLOT 5 装 x8 网卡，保留 Auto。配对槽若希望一张显卡独用 x16，请将对应行设为 Auto，按手册留空共享槽，最后查看实际协商宽度。

拆分需要转接卡的第二个盘位接到正确的通道。只看到第一块 SSD 以 x4 运行不足以证明拆分成功。建议用非启动盘逐个测试盘位，换盘前完整关机、断开交流电并等主板待机灯熄灭。Linux / PVE 可用 `lspci -tv`、`lspci -vv` 和 `lsblk`，Windows 可在设备管理器按连接查看 NVMe 控制器。更换配置后核对网卡、启动盘和直通设备，PCI 地址及依赖地址的接口名可能变化。不要仅靠远程网络操作。

本板已有 40 通道 Xeon E5 v3 的开机、菜单和部分链路测试。模拟测试覆盖的组合见 [测试记录](verification/evidence/sim.log)。28 通道 CPU、所有转接卡以及五槽同时连接十块盘均未完成实机验证。

## PCIe 插槽设置截图

在 **Advanced → PCIe Slots** 中，前两行分别设置两组插槽，第三行单独设置 SLOT 5。图中 SLOT 1 到 SLOT 4 各用 x8，SLOT 5 拆成两路 x4。

[![BIOS 的 PCIe Slots 菜单，前两行均为 x8 / x8，SLOT 5 为 x4x4](docs/images/pcie-slots.webp)](docs/images/pcie-slots.webp)

## 用 USB BIOS Flashback 刷写

1. **先准备退路。** 确认主板丝印，备份数据及磁盘加密恢复密钥，拍下 SATA/RAID、启动方式、引导顺序、虚拟化与 PCIe 配置。准备两只贴好标签的 U 盘，分别存放原版和修改版。两只盘上的文件都必须叫 `X99WSI.CAP`。如果系统盘依赖第二个拆分盘位，先准备不依赖拆分的启动方案。
2. **从旧 IOU 版升级时**，若 V2.0 的 Advanced → IIO 0 前两行有单独的 x16 或第三行有单独的 x8，请先将这些值改为 Auto，按 F10 并确认仍能启动。已是 SLOT 菜单或原厂 BIOS 可跳过此步。
3. **制作 U 盘。** 建议 USB 2.0，MBR 单分区、FAT32。格式化会清除盘内数据。将核验过的 CAP 直接放根目录，避免双扩展名、下载编号和同名混淆。再校验一次盘上的文件。
4. **关机，保留待机电源。** 将修改版 U 盘插入后面板 USB 2.0 **7/8 这一组的下口**。上口供 Q-Code Logger 使用。按住 **USB BIOS Flashback** 键约 3 秒，看到指示灯闪三次后松开。
5. **等待持续闪烁结束并熄灯。** 期间不要开机、拔盘、断电、复位或按 Clear CMOS。若仅闪约 5 秒后常亮，按手册视为启动失败。检查文件名、文件、格式及端口。仍拒绝修改版时停止，使用原版恢复。
6. **首次启动。** 给内存训练留足时间。按 Del 进 BIOS，英文 Main 页应显示 `BIOS 4001 | V2.2`。系统工具继续显示 4001 属正常现象。先检查存储、启动和虚拟化设置，再逐行改拆分配置，按 F10 保存，重进 BIOS 确认。不要直接导入旧版配置文件。

## 无编程器恢复

| 遇到的情况 | 建议做法 |
|---|---|
| 还能进 BIOS，只有设备消失 | 将刚改的那一行恢复 Auto，保存后重新核对。原来依赖拆分的盘位可能不再可见。不要初始化或格式化消失后又出现的阵列磁盘 |
| 改设置后无法自检 | 确认刷写已经结束。关机、断开交流电，等主板待机灯熄灭。按手册 §1.2.6 使用板载 CLR_CMOS 键，恢复最小硬件配置，再接电启动。它只清设置，不会刷回原版 |
| 无法进入 BIOS，或希望退回原厂 | 换用装有**原厂 4001** 的恢复 U 盘，重新执行上面第 3–6 步。Flashback 不依赖 Windows、PVE 或 BMC 网页。原版不会显示 V2.2，需手动恢复原有存储和启动设置 |
| 正确的原版也无法启动 Flashback，或刷完仍不自检 | 更换已知正常的 FAT32 U 盘并复核端口、供电、CPU 和内存。仍失败就停止反复刷写，安排专业检修或外部编程器恢复 |

[主板手册](https://dlcdnets.asus.com/pub/ASUS/mb/Socket2011-R3/X99-WS_IPMI/Manual/E13678_X99-WS_IPMI_UM_V4_WEB.pdf) 第 1-16、2-11、2-13、3-1 页 · [华硕 Flashback 指南](https://www.asus.com/us/support/faq/1038568/) · [离线复现与验证](BUILD.md)
