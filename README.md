# TWRP 3.7.1 for Meizu 17 (m1872) · Android 13

魅族 17（代号 m1872，Android 13）定制 TWRP 恢复环境。基于社区 TWRP 3.7.1 镜像重打包，重点解决 **自动解密**、**卡启动画面（splash）** 与 **控制台中文乱码** 三个问题。

## 主要特性

- **自动解密 `/data`**：替换/对齐 keymaster、gatekeeper 与 qseecomd 版本（AVB footer 携带正确的 OS / vendor patchlevel 属性），并在 `recovery` 与 `libtar` 中补丁 `Decrypt_CE_storage` 使用空 secret，FBE + CE 自动完成解密，无需输入密码。
- **修复卡 splash**：内核 ESD 自检在 bootloader `cont_splash` 状态下会误判 `PANEL_DEAD`，导致界面冻结。补丁 `libminuitwrp.so` 的 `MinuiBackendDrm::Init()`，首次 `drmModeSetCrtc` 后自动执行 `Blank(true) → usleep(250ms) → Blank(false)`，触发面板完整 `dsi_panel_disable/enable` 重初始化，开机直接进主界面。
- **控制台中文正常显示**：原 `DroidSansMono.ttf` 无中文字形，解密日志中的中文显示为方框。将 Droid Sans Mono 的等宽 ASCII 与 Droid Sans Fallback 的 CJK 字形合并为 `assets/DroidSansMonoCJK.ttf`，替换控制台 `fixed` 字体；GUI 字体保持原样。
- **中文界面**：默认语言包 zh_CN，含截图、震动等本地化修正。
- 保留原厂内核、dtbo、dtb 与签名 footer，适配 64 MiB recovery 分区。

## 目录内容

| 路径 | 说明 |
| --- | --- |
| [Releases](https://github.com/2001xiaoli/twrp-3.7.1_meizu17_m1872_android13/releases) | 可直接刷入的完整 recovery 镜像（64 MiB，作为 Release 附件提供） |
| `build_twrp.py` | 最终构建脚本（卡 splash 修复 + 控制台 CJK 字体） |
| `align_keymaster.py` | 从 vendor 镜像提取并对齐 keymaster / gatekeeper 依赖库 |
| `patch_vibrate.py`、`patch_flip.py`、`ext4.py`、`elf.py` | 构建脚本依赖的补丁与解析模块 |
| `assets/DroidSansMonoCJK.ttf` | 合并后的等宽 + 中文字形控制台字体 |

## 下载与刷入

从本仓库的 [Releases](https://github.com/2001xiaoli/twrp-3.7.1_meizu17_m1872_android13/releases) 下载 `twrp-3.7.1_m1872_android13.img`（64 MiB，MD5 `61b2a40c36ca4ffe2916199c3d4ab0c4`）。

在 bootloader / fastboot 模式下：

```bash
fastboot flash recovery twrp-3.7.1_m1872_android13.img
fastboot reboot recovery
```

也可在已能进入 recovery 的设备上直接写分区（先备份原 recovery）：

```bash
adb push twrp-3.7.1_m1872_android13.img /tmp/
adb shell dd if=/tmp/twrp-3.7.1_m1872_android13.img of=/dev/block/bootdevice/by-name/recovery
```

刷入前请自行备份原 recovery 分区与重要数据。

## 构建

`build_twrp.py` 为针对本机工作目录编写的重打包脚本，使用绝对路径读取预先解包的基线镜像、ramdisk、原厂 recovery.img 与字库备份，再生成最终镜像。若在其它机器上构建，请先按脚本顶部常量准备好对应的输入文件并修改路径：

```bash
python3 build_twrp.py
```

脚本会输出每步补丁状态、ramdisk 大小、数据区预算（需在 64 MiB 分区内），并在 `out/` 下产出一个 64 MiB 镜像；该镜像作为 Release 附件发布，不放进仓库。

## 版本演进

- `a28`：自动解密可用版本（keymaster / gatekeeper 库替换 + CE 空 secret 补丁 + 原厂签名 footer）。
- `a32`：在 `a28` 基础上修复卡 splash，实测开机约 7 s 完成面板重初始化，不再需要手动灭/亮屏。
- 当前版本：补齐控制台中文字形，解决解密日志乱码。

## 致谢

- Team Win Recovery Project（TWRP 3.7.1）
- 社区 TWRP 3.4.2B-0623-MEIZU17-CN-wzsx150 基线
- 魅族 17 原厂字库 / recovery 镜像

本项目仅供学习与备份使用，按现状提供，不附带任何保证。刷机有风险，操作前请自行备份。
