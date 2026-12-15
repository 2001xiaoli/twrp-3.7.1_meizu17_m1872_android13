import sys,os,io,struct,gzip,lzma,hashlib
from patch_vibrate import patch as vpatch
from patch_flip import patch as fpatch
from align_keymaster import build as kmbuild, vget
W="/Users/lhj/WorkBuddy/spaces/2026_12_14_14-22-38/twrp13"
UMI=f"{W}/work/umi/ramdisk.cpio"
STOCK13="/Users/lhj/Downloads/17字库/字库备份_1797228546828/recovery.img"
TWRP_OLD="/Users/lhj/Downloads/recovery-TWRP-3.4.2B-0623-MEIZU17-CN-wzsx150.img"
OUT=f"{W}/out/twrp-3.7.1_m1872_android13.img"
PART=67108864; A=lambda n:(n+4095)//4096*4096
MONO_CJK=open(f"{W}/assets/DroidSansMonoCJK.ttf","rb").read()   # 等宽+CJK 合并字体

# ---------- fstab ----------
core = """system                                                  /system                ext4    rw,barrier=1,discard                                                                          wait,logical
vendor                                                  /vendor                ext4    rw,barrier=1,discard                                                                          wait,logical
system_ext                                              /system_ext            ext4    rw,barrier=1,discard                                                                          wait,logical
/dev/block/bootdevice/by-name/metadata                  /metadata              ext4    noatime,nosuid,nodev,discard                                                                  wait,check,formattable,wrappedkey
/dev/block/bootdevice/by-name/userdata                  /data                  f2fs    noatime,nosuid,nodev,discard,reserve_root=32768,resgid=1065,fsync_mode=nobarrier,inlinecrypt wait,check,formattable,fileencryption=ice,wrappedkey,keydirectory=/metadata/vold/metadata_encryption,quota,reservedsize=128M,sysfs_path=/sys/devices/platform/soc/1d84000.ufshc,checkpoint=fs
/dev/block/bootdevice/by-name/misc                      /misc                  emmc    defaults                                                                                      defaults
"""
old=open(f"{W}/work/recovery-TWRP-3.4.2B-0623-MEIZU17-CN-wzsx150/root/etc/twrp.fstab").read()
skip={"/system_root","/vendor","/system_ext","/metadata","/data","/misc"}
extra=[]
for l in old.splitlines():
    l=l.rstrip()
    if not l or l.lstrip().startswith("#"): continue
    parts=l.split()
    if len(parts)>=2 and parts[0] in skip: continue
    extra.append(l)
FSTAB = core                      # fs_mgr 格式 → /system/etc/recovery.fstab
head_v2 = """/system            ext4     /dev/block/mapper/system                  flags=display="System";backup=0;logical
/vendor            ext4     /dev/block/mapper/vendor                  flags=display="vendor";logical
/system_ext        ext4     /dev/block/mapper/system_ext              flags=display="system_ext";backup=0;logical
/data              f2fs     /dev/block/bootdevice/by-name/userdata     flags=fileencryption=ice;wrappedkey;keydirectory=/metadata/vold/metadata_encryption
/metadata          ext4     /dev/block/bootdevice/by-name/metadata     flags=display="metadata";backup=1;wrappedkey"""
TWRPF = head_v2+"\n"+"\n".join(extra)+"\n"   # TWRP v2 → /system/etc/twrp.fstab

# ---------- props ----------
prop=open(f"{W}/work/umi/root/prop.default",encoding='utf8',errors='replace').read()
for a,b in [("XIAOMI_umi","meizu 17"),("twrp_umi","twrp_meizu17"),("xiaomi","Meizu"),("umi","meizu17")]:
    prop=prop.replace(a,b)
# ---- a18: keymaster 版本绑定修复 v3（最终解）----
# 反汇编 libqtikeymaster4.so Keymaster4Device 构造函数确认 configure() 传 3 个参数：
#   OS_VERSION(705)       <- ro.build.version.release        = 13
#   OS_PATCHLEVEL(706)    <- ro.build.version.security_patch = 2024-03-05 (system SPL)
#   VENDOR_PATCHLEVEL(718)<- ro.vendor.build.security_patch = 2022-11-01 (vendor SPL)
# blob 绑定 os=2403/vendor=2211（真实 OS keymint 同源属性）。KM4.1 规定 vendor patchlevel
# 不能被 upgradeKey 修改 → 三者必须与 blob 完全一致才能 begin 成功。
# a16(os=2211,vendor=2211) OS 不符；a17(os=2403,vendor=2403) vendor 不符；本版为唯一正确组合。
for a,b in [
    ("ro.build.version.release=127","ro.build.version.release=13"),
    ("ro.build.version.release_or_codename=127","ro.build.version.release_or_codename=13"),
    ("ro.build.version.security_patch=2127-12-31","ro.build.version.security_patch=2024-03-05"),
    ("ro.build.version.incremental=7","ro.build.version.incremental=1686083085"),
    ("ro.system.build.version.release=127","ro.system.build.version.release=13"),
    ("ro.system.build.version.release_or_codename=127","ro.system.build.version.release_or_codename=13"),
    ("ro.system.build.version.incremental=7","ro.system.build.version.incremental=1686083085"),
    ("ro.vendor.build.version.release=127","ro.vendor.build.version.release=13"),
    ("ro.vendor.build.version.release_or_codename=127","ro.vendor.build.version.release_or_codename=13"),
    ("ro.vendor.build.version.incremental=7","ro.vendor.build.version.incremental=1686083085"),
    ("ro.vendor.build.security_patch=2127-12-31","ro.vendor.build.security_patch=2022-11-01"),
]:
    prop=prop.replace(a,b)
prop+="\nro.system.build.security_patch=2024-03-05\n"
if "ro.product.device=" not in prop:
    prop+="\nro.product.device=meizu17\nro.build.product=meizu17\n"
prop+="ro.twrp.device=meizu17\nro.twrp.target.devices=meizu17\n"
prop+="keymaster_ver=4.x\n"
prop+="persist.sys.timezone=Asia/Shanghai\nro.product.locale=zh-CN\n"
prop+="ro.crypto.dm_default_key.options_format.version=2\n"

# ---------- rc 性能补丁 ----------
RC=open(f"{W}/work/umi/root/init.recovery.qcom.rc",encoding='utf8').read()
PERF="""
# ---- port: 魅族17 需要强制拉起大核，否则 TWRP UI 卡顿 ----
on early-init
    setprop recovery.perf.mode 1

on property:recovery.perf.mode=1
    write /sys/devices/system/cpu/cpu1/online 1
    write /sys/devices/system/cpu/cpu2/online 1
    write /sys/devices/system/cpu/cpu3/online 1
    write /sys/devices/system/cpu/cpu4/online 1
    write /sys/devices/system/cpu/cpu5/online 1
    write /sys/devices/system/cpu/cpu6/online 1
    write /sys/devices/system/cpu/cpu7/online 1
    write /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor performance
    write /sys/devices/system/cpu/cpu1/cpufreq/scaling_governor performance
    write /sys/devices/system/cpu/cpu2/cpufreq/scaling_governor performance
    write /sys/devices/system/cpu/cpu3/cpufreq/scaling_governor performance
    write /sys/devices/system/cpu/cpu4/cpufreq/scaling_governor performance
    write /sys/devices/system/cpu/cpu5/cpufreq/scaling_governor performance
    write /sys/devices/system/cpu/cpu6/cpufreq/scaling_governor performance
    write /sys/devices/system/cpu/cpu7/cpufreq/scaling_governor performance
    write /sys/module/msm_performance/parameters/touchboost 1
"""
if False and "screenkick" not in RC:
    RC += """
service screenkick /system/bin/screenkick.sh
    oneshot
    seclabel u:r:recovery:s0

on boot
    start screenkick
"""
if "recovery.perf.mode" not in RC: RC+=PERF
# 屏蔽可能崩溃重试的 umi 专属服务
for line in ["    start health-hal-2-1","    start boot-hal-1-0","    start partition_check"]:
    RC=RC.replace(line,"#"+line+"   # port: disabled")

# ---------- 魅族 keymaster/TEE 库对齐 ----------
KM,KM_MISS=kmbuild(f"{W}/work/umi/ramdisk.cpio",["libqtikeymaster4.so"])
print(f"keymaster 库对齐 {len(KM)} 个, 缺 {KM_MISS}")

# ---------- 默认中文 + 时区 ----------
ZH=open(f"{W}/work/umi/root/twres/languages/zh_CN.xml",encoding='utf8').read()
ZH=ZH.replace("<display>Chinese (Simplified)</display>","<display>简体中文（默认）</display>")
EN_ORIG=open(f"{W}/work/umi/root/twres/languages/en.xml",encoding='utf8').read()

# ---------- 首帧未 present：UI 起来后自动 DPMS 灭/亮 ----------
KICK = """#!/system/bin/sh
# first frame not presented: emulate two POWER presses (blank then unblank+redraw)
pick() {
  for e in /dev/input/event*; do
    n=$(cat /sys/class/input/${e##*/}/device/name 2>/dev/null)
    case "$n" in *pon*) echo $e; return;; esac
  done
  echo /dev/input/event0
}
press() {
  d=$(pick)
  /system/bin/sendevent $d 1 116 1
  /system/bin/sendevent $d 0 0 0
  (usleep 250000 || sleep 1) 2>/dev/null
  /system/bin/sendevent $d 1 116 0
  /system/bin/sendevent $d 0 0 0
}
sleep 5;  press
sleep 2;  press
sleep 5;  press
sleep 2;  press
""".encode()

# ---------- a23: libtar.so 补丁：CE 解锁传空 secret ----------
# 根因：Flyme13(A13) 的 CE 密钥为 keystore/keymaster 绑定型(stretching=nopassword,
# kEmptyAuthentication -> usesKeystore)。TWRP 旧 SP 流程把 SP secret 传给
# fscrypt_unlock_user_key -> 走 openssl GCM 路径 -> 必败。改为传空 std::string
# 让 vold 走 decryptWithKeystoreKey(keystore2+TA blob，与 metadata 密钥同一条通路)。
# Decrypt_CE_storage: 0x28614="mov w1,w21"(serial 仅日志用,可弃) 0x28618="mov x2,x20"(secret)
#  -> adrp x2,0x5c000 ; add x2,x2,#0xb0  (指向文件内 64B 全零区,等价空 libc++ string)
def patch_sp_empty(d):
    b=bytearray(d)
    assert struct.unpack_from('<I',b,0x28614)[0]==0x2a1503e1
    assert struct.unpack_from('<I',b,0x28618)[0]==0xaa1403e2
    assert bytes(b[0x5c0b0:0x5c0b0+24])==b'\x00'*24
    struct.pack_into('<I',b,0x28614,0x900001a2)  # adrp x2, 0x5c000
    struct.pack_into('<I',b,0x28618,0x9102c042)  # add x2, x2, #0xb0
    print("   [sp-empty] libtar Decrypt_CE_storage patched")
    # a24: 强制 retrieveKey 走 keystore/keymaster 分支（空 secret 检查处改成无条件跳转）
    # 3a1b4: cbz x8, 0x3a25c (B4000548) -> b 0x3a25c (1400002A)
    assert struct.unpack_from('<I',b,0x3a1b4)[0]==0xb4000548
    struct.pack_into('<I',b,0x3a1b4,0x1400002a)
    print("   [force-km] libtar retrieveKey branch forced to Keymaster path")
    return bytes(b)

# a25: 真正的执行代码在 system/bin/recovery（静态链接了同一份 vold KeyStorage 代码），
# libtar.so 只是冗余副本(symbol 重复定义，运行时不走它)。给 recovery 里同样的
# retrieveKey 分支打补丁：0x229ad0 cbz x8,0x229b78 (B4000548) -> b 0x229b78 (1400002A)
def patch_recovery(d):
    b=bytearray(d)
    assert struct.unpack_from('<I',b,0x229ad0)[0]==0xb4000548, hex(struct.unpack_from('<I',b,0x229ad0)[0])
    struct.pack_into('<I',b,0x229ad0,0x1400002a)
    print("   [force-km] recovery retrieveKey branch forced to Keymaster path @0x229ad0")
    return bytes(b)

# a26: recovery 静态链接的 Decrypt_CE_storage 仍把 SP secret 传给 fscrypt_unlock_user_key。
# 只把 retrieveKey 强制到 keymaster 分支还不够：generateAppId() 仍会把 auth.secret
# (SP secret) 拼进 appId，导致与「空 secret 创建」的 keymaster CE blob 不匹配。
# 这里把 x20(secret 指针) 改成指向 0x65000 的全零页（libc++ 空 string），
# 使 appId = secdiscardable hash，和 metadata/DE key 走同一条 keymaster 通路。
def patch_recovery_ce_empty(d):
    b=bytearray(d)
    assert struct.unpack_from('<I',b,0x217b38)[0]==0xaa0203f4, hex(struct.unpack_from('<I',b,0x217b38)[0])
    assert bytes(b[0x65000:0x65000+24])==b'\x00'*24
    pc=0x217b38; page=0x65000
    imm=(page-(pc & ~0xfff))>>12
    insn=0x90000000 | ((imm & 3)<<29) | (((imm>>2)&0x7ffff)<<5) | 20
    struct.pack_into('<I',b,pc,insn)
    print("   [ce-empty] recovery Decrypt_CE_storage -> empty secret (0x65000)")
    return bytes(b)

# ---------- a31: 修「卡 TWRP 启动画面，需电源键灭/亮屏才进 UI」----------
# 实测根因（dmesg，TWRP 3.7.1 启动时）：
#   Init() 在 cont_splash 尚未由内核重初始化的面板上直接 drmModeSetCrtc（只 set_mode，
#   不触发 panel_disable/enable）→ 约 10s 后内核延迟 ESD 自检 reg_read(DMA) 失败：
#   "dsi-ctrl-0: Command transfer failed" → "esd check failed report PANEL_DEAD"；
#   面板被标记 dead，画面冻结在最后一帧(splash)。用户按电源灭/亮时 TWRP 调
#   Blank(true/false) → 内核完整 dsi_panel_disable → dsi_panel_enable(DSI_CMD_SET_ON)，
#   面板恢复，当前缓冲(已画好的 UI)显示出来，之后 flip 也恢复正常。
# 修复：Init() 首次 SetCrtc 成功后立即主动做一次 Blank(true)→250ms→Blank(false)
#   (即灭/亮各一次，等价于用户手动按电源的恢复序列)，让内核完成面板重初始化，
#   后续 ESD 自检正常、UI 首帧正常呈现。末次 Blank(false) 用 current_buffer=0 的
#   surface[0]（正是 Init 返回值），与 Init 正常返回路径一致。
# 代码布局：0x1b530 cbz w0,0x1b544(成功返回) 改为跳到 0x1b570 的代码洞
#   (原 0x1b570..0x1b5a0 是 Init 里 malloc/calloc/GRSurface 失败的错误分支，
#    正常路径不经过；保留 0x1b5a4 的错误汇合点)。
def patch_minui_drm(d):
    b=bytearray(d)
    assert struct.unpack_from('<I',b,0x1b530)[0]==0x340000a0, hex(struct.unpack_from('<I',b,0x1b530)[0])
    assert struct.unpack_from('<I',b,0x1b570)[0]==0xd0ffffa0
    assert struct.unpack_from('<I',b,0x1b5a0)[0]==0x94000158
    assert struct.unpack_from('<I',b,0x1b5a4)[0]==0x17ffff97
    words=[
        (0x1b530,0x34000200),  # cbz  w0, 0x1b570      ; SetCrtc 成功后走恢复序列
        (0x1b570,0x52800021),  # mov  w1, #1
        (0x1b574,0x94000068),  # bl   0x1b714          ; Blank(true)  -> DrmDisableCrtc
        (0x1b578,0x529a1200),  # movz w0, #0xd090
        (0x1b57c,0x72a00060),  # movk w0, #3, lsl #16  ; w0=250000 us
        (0x1b580,0x9400b480),  # bl   usleep@plt
        (0x1b584,0xd0000188),  # adrp x8, 0x4d000
        (0x1b588,0x52800029),  # mov  w9, #1
        (0x1b58c,0xb9037909),  # str  w9, [x8, #0x378]  ; current_buffer=1 (同 Init 原路径的 surface[1])
        (0x1b590,0x2a1f03e1),  # mov  w1, wzr
        (0x1b594,0x94000060),  # bl   0x1b714          ; Blank(false) -> DrmEnableCrtc(surface[1])
        (0x1b598,0xd0000188),  # adrp x8, 0x4d000
        (0x1b59c,0xb903791f),  # str  wzr, [x8, #0x378] ; current_buffer=0，与 Init 返回 surface[0] 一致
        (0x1b5a0,0x17ffffe9),  # b    0x1b544          ; 返回 GRSurfaceDrms[0]
    ]
    for a,w in words: struct.pack_into('<I',b,a,w)
    print("   [panel-reinit] minui Init: SetCrtc 后 Blank(true)/usleep(250ms)/Blank(false) 补丁已打")
    return bytes(b)

# ---------- cpio ----------
def parse(buf):
    off=0;out=[]
    while True:
        f=[int(buf[off+6+i*8:off+6+(i+1)*8],16) for i in range(13)]
        nm=buf[off+110:off+110+f[11]-1].decode('utf8','replace')
        q=(off+110+f[11]+3)&~3; d=buf[q:q+f[6]]; q=(q+f[6]+3)&~3
        if nm=="TRAILER!!!": out.append((f,nm,b"")); return out
        out.append((f,nm,d)); off=q
def emit(ents):
    b=io.BytesIO()
    for f,nm,data in ents:
        ino,mode,uid,gid,nlink,mtime,fsize,dmaj,dmin,rmaj,rmin,nsize,chk=f
        nb=nm.encode(); fs=len(data)
        b.write(b"070701"+f"{ino:08x}{mode:08x}{uid:08x}{gid:08x}{nlink:08x}{mtime:08x}{fs:08x}{dmaj:08x}{dmin:08x}{rmaj:08x}{rmin:08x}{len(nb)+1:08x}{0:08x}".encode())
        b.write(nb+b"\0"); b.write(b"\0"*((4-((110+len(nb)+1)%4))%4))
        b.write(data); b.write(b"\0"*((4-fs%4)%4))
    return b.getvalue()

DROP={"vendor/etc/init/vendor.qti.hardware.vibrator.service.xiaomi_kona.rc",
      "vendor/etc/init/init.batterysecret.rc"}
ents=parse(open(UMI,'rb').read()); new=[]; tr=None; maxino=0
for f,nm,d in ents:
    maxino=max(maxino,f[0])
    if nm=="TRAILER!!!": tr=(f,nm,d); continue
    if nm in DROP: continue
    if nm=="system/etc/recovery.fstab": d=FSTAB.encode()
    if nm=="prop.default": d=prop.encode()
    if nm=="init.recovery.qcom.rc": d=RC.encode()
    if nm=="twres/languages/en.xml": d=ZH.encode()
    # ---- 控制台字体补 CJK 字形（原 DroidSansMono 无中文字形 → 解密日志整行方块）----
    # 字体 = DroidSansMono(等宽 ASCII) + DroidSansFallback(CJK) 合并，仅替换控制台用的 fixed 字体文件，
    # 不动 ui.xml（fixed → DroidSansMono.ttf），GUI 的 RobotoCondensed 保持原样。
    if nm=="twres/fonts/DroidSansMono.ttf":
        d=MONO_CJK
        print(f"   [font] 控制台字体替换为等宽+CJK 合并字体 {len(d)} B")
    if nm in ("system/bin/android.hardware.keymaster@4.0-service-qti",
              "system/bin/android.hardware.gatekeeper@1.0-service-qti"):
        base=nm.split("/")[-1]
        vb=vget("/bin/hw/"+base)
        if vb:
            print(f"   [hal] {base}: {len(d)} -> {len(vb)} B (魅族13版)"); d=vb
    if nm=="system/bin/qseecomd":
        vq=vget("/bin/qseecomd")
        if vq: print("   [qseecomd] 换魅族13版本", len(d), "->", len(vq)); d=vq
    if nm=="system/etc/ueventd.rc":
        s=d.decode('utf8','replace')
        add=""
        if "/dev/qseecom" not in s: add+="/dev/qseecom            0660   system     drmrpc\n"
        if "/dev/spcom" not in s:   add+="/dev/spcom              0660   system     drmrpc\n"
        if "/dev/tee0" not in s:    add+="/dev/tee0               0660   system     drmrpc\n"
        if "/dev/spss_utils" not in s: add+="/dev/spss_utils         0660   system     drmrpc\n"
        if add: d=(s+add).encode()
    if nm=="system/lib64/libtar.so":
        d=patch_sp_empty(d)
    if nm=="system/bin/recovery":
        d=patch_recovery_ce_empty(patch_recovery(d))
    if nm.endswith(".so"):
        nd,ok=vpatch(d)
        if ok: print("   [vibrate] 补丁:",nm); d=nd
    if nm=="system/lib64/libminuitwrp.so":
        d=patch_minui_drm(d)
    new.append((f,nm,d))
# keymaster 库：已存在则替换，否则新增
have_names={e[1] for e in new}
for name,blob in KM.items():
    path="vendor/lib64/"+name
    if path in have_names:
        new=[(f,nm,(blob if nm==path else dd)) for f,nm,dd in new]
    else:
        ino=maxino+1; maxino+=1
        new.append(([ino,0o100755,0,0,1,0,len(blob),0,0,0,0,len(path)+1,0],path,blob))

if False and "system/bin/screenkick.sh" not in have_names:
    ino=maxino+1; maxino+=1
    new.append(([ino,0o100755,0,0,1,0,len(KICK),0,0,0,0,len("system/bin/screenkick.sh")+1,0],"system/bin/screenkick.sh",KICK))

# 新增 twrp.fstab（内容同 recovery.fstab）
ino=maxino+1
new.append(([ino,0o100644,0,0,1,0,len(TWRPF),0,0,0,0,len("system/etc/twrp.fstab")+1,0],"system/etc/twrp.fstab",TWRPF.encode()))
new.append(tr)
cpio=emit(new)
print(f"cpio 条目 {len(new)-1}  raw={len(cpio)/1048576:.2f}MiB")
lz=lzma.compress(cpio,format=lzma.FORMAT_ALONE,preset=9|lzma.PRESET_EXTREME)
print(f"LZMA ramdisk = {len(lz)/1048576:.2f} MiB  (magic {lz[:3].hex()})")

# ---------- 组镜像 ----------
s=open(STOCK13,'rb').read(); ks=struct.unpack('<I',s[8:12])[0]
dtsz,dtoff=struct.unpack('<IQ',s[0x660:0x66c]); hsz=struct.unpack('<I',s[0x66c:0x670])[0]
dtbsz,dtbaddr=struct.unpack('<IQ',s[0x670:0x67c])
dtbo=s[dtoff:dtoff+dtsz]; dtb=s[A(dtoff+dtsz):A(dtoff+dtsz)+dtbsz]
t=open(TWRP_OLD,'rb').read(); TPL=t[57802752:57802752+512]; salt=TPL[256+140:256+172]
r=A(4096+ks); d1=A(r+len(lz)); d2=A(d1+len(dtbo)); img_size=A(d2+len(dtb))
print(f"数据区预算: kernel {ks/1048576:.2f} + ramdisk {len(lz)/1048576:.2f} + dtbo {len(dtbo)/1048576:.2f} + dtb {len(dtb)/1048576:.2f} = {img_size/1048576:.2f} MiB")
assert img_size+512+64<=PART,"超分区"
img=bytearray(PART)
img[:4096]=s[:4096]; img[4096:4096+ks]=s[4096:4096+ks]
img[r:r+len(lz)]=lz; img[d1:d1+len(dtbo)]=dtbo; img[d2:d2+len(dtb)]=dtb
struct.pack_into('<I',img,0x10,len(lz))
struct.pack_into('<I',img,0x660,len(dtbo)); struct.pack_into('<Q',img,0x664,d1)
struct.pack_into('<I',img,0x66c,hsz)
struct.pack_into('<I',img,0x670,len(dtb)); struct.pack_into('<Q',img,0x674,dtbaddr)
cmd=s[0x40:0x240].split(b'\0')[0].decode()
if "androidboot.selinux" not in cmd: cmd+=" androidboot.selinux=permissive"
cb=cmd.encode(); img[0x40:0x240]=cb+b'\0'*(512-len(cb))
# ---- a19: footer vbmeta 携带 AVB 属性（keymaster 版本状态的真正来源）----
# 真实 OS 开机时 ABL 经 vbmeta 属性喂 TA：system.security_patch=2024-03-05(OS_PATCHLEVEL)、
# vendor.security_patch=2022-11-01(VENDOR_PATCHLEVEL)、*.os_version=13。
# 原 TPL footer 无任何属性 → TA 版本全 0 → 密钥永不匹配(-62/-38，改系统属性无效的原因)。
DUMP="/Users/lhj/Downloads/17字库/字库备份_1797228546828"

def vbmeta_props(path):
    d=open(path,'rb').read()
    auth_sz,aux_sz=struct.unpack('>QQ',d[12:28])
    desc_off,desc_sz=struct.unpack('>QQ',d[96:112])
    base=256+auth_sz+desc_off
    out=[]
    off=base; end=base+desc_sz
    while off+16<=end:
        tag,nmilli=struct.unpack('>QQ',d[off:off+16])
        if tag==0:                      # property descriptor，原样拷贝
            out.append(d[off:off+16+nmilli])
        off+=16+nmilli
    return out

# a20: 只带原厂 recovery footer 里那 4 条属性（recovery.fingerprint x2 + boot.os_version + boot.security_patch）
# a19 塞了 main+vbmeta_system 的 16 条属性 → ABL 拒绝掉 fastboot；原厂只用 4 条就够
def stock_footer_props():
    st=open(f"{W}/out/recovery_stock_m1872_android13.img",'rb').read()
    fo=st[67108864-64:]
    vo,vs=struct.unpack('>QQ',fo[20:36])
    d=st[vo:vo+vs]
    auth_sz,aux_sz=struct.unpack('>QQ',d[12:28])
    desc_off,desc_sz=struct.unpack('>QQ',d[96:112])
    base=256+auth_sz+desc_off
    out=[]; off=base; end=base+desc_sz
    while off+16<=end:
        tag,nmilli=struct.unpack('>QQ',d[off:off+16])
        if tag==0: out.append(d[off:off+16+nmilli])
        off+=16+nmilli
    return out
props=stock_footer_props()
print(f"AVB property descriptors: {len(props)} 个, 共 {sum(len(p) for p in props)} B")

# ---- a21: footer 直接使用原厂签名的 2560B vbmeta 原文 ----
# a19/a20 证明 ABL 拒绝「无签名 vbmeta + 属性」。原厂签名块（algo=2，真签名+4 属性）
# 与 stock recovery 开机呈现的 ROT/属性完全一致（正是密钥 blob 绑定的环境）。
# 代价：块内 hash 描述符对应原厂 recovery 镜像 → 对我们镜像 hash 不匹配；
# 赌 unlocked(orange) 下 ABL 容忍验证失败继续引导。
# a21 footer：原厂 recovery 签名 vbmeta 原文（2560B，algo=2，4 属性）；a22 主 vbmeta 方案
# 被 ABL 拒绝(链/hashtree 描述符) → 回退到 a21 的 footer（唯一确认能引导的）
ST=open(f"{W}/out/recovery_stock_m1872_android13.img",'rb').read()
sf=ST[PART-64:]
svo,svs=struct.unpack('>QQ',sf[20:36])
vb=ST[svo:svo+svs]
assert vb[:4]==b'AVB0' and len(vb)==2560
print(f"footer vbmeta = stock signed block (a21), {len(vb)} B")
img[img_size:img_size+len(vb)]=vb
fo=bytearray(64); fo[:4]=b'AVBf'; struct.pack_into('>II',fo,4,1,0)
struct.pack_into('>QQQ',fo,12,img_size,img_size,len(vb)); img[PART-64:]=fo
open(OUT,'wb').write(bytes(img))
print("written",OUT)
