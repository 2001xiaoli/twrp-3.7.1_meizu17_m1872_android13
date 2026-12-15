# TWRP 3.7.1 for Meizu 17 (m1872) · Android 13

魅族 17（代号 m1872，Android 13）定制 TWRP 恢复环境。


## 目录内容

| 路径 | 说明 |
| --- | --- |
| `build_twrp.py` | 构建脚本 |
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

刷入前请自行备份原 recovery 分区与重要数据。

## 构建

`build_twrp.py` 为针对本机工作目录编写的重打包脚本，使用绝对路径读取预先解包的基线镜像、ramdisk、原厂 recovery.img等，再生成最终镜像。若在其它机器上构建，请先按脚本顶部常量准备好对应的输入文件并修改路径：

```bash
python3 build_twrp.py
```

脚本会输出每步补丁状态、ramdisk 大小、数据区预算（需在 64 MiB 分区内），并在 `out/` 下产出一个 64 MiB 镜像；该镜像作为 Release 附件发布。


本项目仅供学习与备份使用，按现状提供，不附带任何保证。刷机有风险，操作前请自行备份。
