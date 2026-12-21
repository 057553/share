#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Share v3.9.6 Miuix 皮肤 + 改包名共存补丁（阶段 B 第 1 步）。

在 apktool 解包工程上执行：
  1. AndroidManifest.xml：package 无条件强制写成 com.hengye.share.skin
     + **所有** android:authorities 改写 + application label
  2. smali：同步硬编码的 authorities / 包名字符串（白名单字面量，不动类引用）
  3. res/values/colors.xml：追加 Miuix 色板
  4. res/values/styles.xml：a3a/a3d/a3n/a3o/a3p/a2y/a30/a32 换成 Miuix 色
  5. res/drawable：新增两个胶囊圆角 shape，并替换 b5/b6/b7/rh 的 @drawable 背景引用

只做文本级修改，不改任何 smali 类路径（业务类仍为 com/hengye/share/...）。

【本轮修正要点】
分支 decoded/share_full 当前状态可能已被上一轮脚本改过，package 与 smali 字面量
存在 com.hengye.share / com.hengye.share.miuix 两种现状写法，因此：
  * package：一律 package="[^"]*" -> package="com.hengye.share.skin"，不依赖旧值。
  * authorities：全部改写。
      - 以 com.hengye.share 开头的（含 .miuix / .skin.miuix 残留）统一收敛为
        com.hengye.share.skin 前缀；
      - 其它（如 com.wbp.sdk.*）追加 ".skin" 后缀。
  * smali：白名单同时覆盖 com.hengye.share 与 com.hengye.share.miuix 两种现状，
    统一输出 com.hengye.share.skin 前缀；并追加 com.wbp.sdk.* 运行时 authority。
"""
import io
import os
import re
import sys

OLD = "com.hengye.share"
NEW = "com.hengye.share.skin"
LABEL = "Share Miuix Skin"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve_decoded():
    env = os.environ.get("SKIN_DECODED_DIR")
    if env:
        return env
    for cand in (os.path.join(ROOT, "decoded", "share_full"),
                 os.path.join(ROOT, "decoded")):
        if os.path.isdir(cand):
            return cand
    return os.path.join(ROOT, "decoded", "share_full")


DEC = resolve_decoded()

# ---------------------------------------------------------------- manifest --

# 已知「非包名前缀」的 authority，追加 .skin 后缀即可（避免与原版冲突）
SUFFIX_AUTHORITIES = (
    "com.wbp.sdk.WBPProvider.1004",
)

# ------------------------------------------------------------------- smali --

def _lit(old_tail, new_tail):
    return (OLD + old_tail, NEW + new_tail)


# 仅改这些字面量（都是运行时字符串，不是类名）。
# 键为「现状可能出现的写法」，值为统一输出。
SMALI_LITERALS = {}

# 1) 现状 com.hengye.share（原始）
# 2) 现状 com.hengye.share.miuix（上一轮脚本产物）
for _base in (OLD, OLD + ".miuix", OLD + ".skin", OLD + ".skin.miuix"):
    for _tail in ("", ".fileProvider", ".model.ShareWeiboProvider",
                  ":tools", ".topic:", ".http:", ".mention:",
                  ".mention:@", ".playstatechanged", ".togglepause",
                  ".stop", ".start", ".pause", ".metachanged",
                  ".refresh", ".musicservicecommand", ".shutdown",
                  ".queuechanged", ".positionchanged",
                  ".ACTION_TIMING_PUBLISH",
                  ".broadcast.permission1004"):
        _tail_new = _tail
        if _tail == ".broadcast.permission1004":
            _tail_new = ".broadcast.permission1004"
        SMALI_LITERALS[_base + _tail] = NEW + _tail_new

# 复合字面量（含前缀/后缀包裹），需完整匹配
SMALI_LITERALS.update({
    "content://com.hengye.share.model.ShareWeiboProvider/":
        "content://" + NEW + ".model.ShareWeiboProvider/",
    "content://com.hengye.share.miuix.model.ShareWeiboProvider/":
        "content://" + NEW + ".model.ShareWeiboProvider/",
    "content://com.hengye.share.skin.miuix.model.ShareWeiboProvider/":
        "content://" + NEW + ".model.ShareWeiboProvider/",
    "app_webview_com.hengye.share:tools":
        "app_webview_" + NEW + ":tools",
    "app_webview_com.hengye.share.miuix:tools":
        "app_webview_" + NEW + ":tools",
    "android.resource://com.hengye.share/":
        "android.resource://" + NEW + "/",
    "android.resource://com.hengye.share.miuix/":
        "android.resource://" + NEW + "/",
    "Android/data/com.hengye.share/.UTSystemConfig":
        "Android/data/" + NEW + "/.UTSystemConfig",
    "Android/data/com.hengye.share.miuix/.UTSystemConfig":
        "Android/data/" + NEW + "/.UTSystemConfig",
    "Android/data/com.hengye.share/.DataStorage":
        "Android/data/" + NEW + "/.DataStorage",
    "Android/data/com.hengye.share.miuix/.DataStorage":
        "Android/data/" + NEW + "/.DataStorage",
    "/Android/data/com.hengye.share/.UTSystemConfig/Global/Alvin2.xml":
        "/Android/data/" + NEW + "/.UTSystemConfig/Global/Alvin2.xml",
    "/Android/data/com.hengye.share.miuix/.UTSystemConfig/Global/Alvin2.xml":
        "/Android/data/" + NEW + "/.UTSystemConfig/Global/Alvin2.xml",
})

# 3) 非包名前缀的 wbp 运行时 authority（避免与原版 provider 冲突）
for _a in SUFFIX_AUTHORITIES:
    SMALI_LITERALS[_a] = _a + ".skin"

STRING_TOKEN = re.compile(r'"(?:[^"\\\n]|\\.)*"')

# ------------------------------------------------------------------- colors --

MIUIX_COLORS = [
    ("miuix_surface", "#FFF7F8FA"),
    ("miuix_surface_container", "#FFFFFFFF"),
    ("miuix_primary", "#FF3482FF"),
    ("miuix_on_primary", "#FFFFFFFF"),
    ("miuix_on_surface", "#FF1A1A1A"),
    ("miuix_on_surface_variant", "#FF8A8F99"),
    ("miuix_outline", "#1A000000"),
]

# ------------------------------------------------------------------- styles --

ATTR_MAP = {
    "a3a": "@color/miuix_surface",
    "a3d": "@color/miuix_on_surface",
    "a3n": "@color/miuix_primary",
    "a3o": "@color/miuix_primary",
    "a3p": "@color/miuix_primary",
    "a2y": "@color/miuix_primary",
    "a30": "@color/miuix_primary",
    "a32": "@color/miuix_primary",
}

# ---------------------------------------------------------------- drawables --

CAPSULE_DRAWABLE = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="@color/miuix_surface_container" />
    <corners android:radius="28.0dip" />
</shape>
"""

ACTION_CAPSULE_DRAWABLE = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="#E6FFFFFF" />
    <corners android:radius="24.0dip" />
</shape>
"""

LAYOUT_DRAWABLE = {
    "b5.xml": "miuix_capsule_bg",
    "b6.xml": "miuix_action_capsule_bg",
    "b7.xml": "miuix_action_capsule_bg",
    "rh.xml": "miuix_action_capsule_bg",
}


def read(path):
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


# ================================================================== manifest


def new_authority(value):
    """把任意现状 authority 收敛到不与原版冲突的新值。"""
    v = value.strip()
    # 已经是我们想要的结果（含 .skin 后缀的 wbp / com.hengye.share.skin 前缀）
    if v.startswith(NEW):
        # 处理上一轮残留 com.hengye.share.skin.miuix.*
        rest = v[len(NEW):]
        if rest.startswith(".miuix"):
            rest = rest[len(".miuix"):]
        elif rest.startswith(".skin"):
            rest = rest[len(".skin"):]
        return NEW + rest
    if v.startswith(OLD):
        rest = v[len(OLD):]
        # 去掉上一轮脚本留下的 .miuix / .skin(.miuix) 中间段
        for junk in (".skin.miuix", ".miuix", ".skin"):
            if rest.startswith(junk):
                rest = rest[len(junk):]
                break
        return NEW + rest
    # 其它 authority（如 com.wbp.sdk.*）：加 .skin 后缀
    return v + ".skin"


def patch_manifest():
    path = os.path.join(DEC, "AndroidManifest.xml")
    if not os.path.isfile(path):
        print("[manifest] 未找到 AndroidManifest.xml，跳过")
        return 0, 0, 0
    text = read(path)

    old_pkgs = re.findall(r'\bpackage="([^"]*)"', text)
    print("[manifest] 改前 package = %s" % old_pkgs)
    old_auths = re.findall(r'android:authorities="([^"]*)"', text)
    print("[manifest] 改前 authorities 共 %d 条：" % len(old_auths))
    for a in old_auths:
        print("[manifest]   - %s" % a)

    # package：无条件强制写入，不依赖旧值
    text, n_pkg = re.subn(r'\bpackage="[^"]*"',
                          'package="%s"' % NEW, text, count=1)

    # authorities：全部改写
    auth_log = []

    def auth_repl(m):
        before = m.group(1)
        after = new_authority(before)
        auth_log.append((before, after))
        return 'android:authorities="%s"' % after

    text, n_auth = re.subn(r'android:authorities="([^"]*)"', auth_repl, text)

    # application label
    n_label = 0
    m = re.search(r"<application\b[^>]*>", text, re.S)
    if m:
        tag = m.group(0)
        new_tag, k = re.subn(r'android:label="[^"]*"',
                             'android:label="%s"' % LABEL, tag, count=1)
        if k:
            text = text[:m.start()] + new_tag + text[m.end():]
            n_label = k

    write(path, text)

    print("[manifest] authorities 改写明细（%d 条）：" % len(auth_log))
    for before, after in auth_log:
        flag = "  " if before != after else "= "
        print("[manifest]   %s%s -> %s" % (flag, before, after))
    print("[manifest] 改后：package 写入 %s（%d 处），authorities 改写 %d 处，"
          "label 替换 %d 处" % (NEW, n_pkg, n_auth, n_label))
    return n_pkg, n_auth, n_label


# ===================================================================== smali


def patch_smali():
    smali_dirs = [d for d in sorted(os.listdir(DEC))
                  if d.startswith("smali") and os.path.isdir(os.path.join(DEC, d))]
    print("[smali] 目录：%s" % ", ".join(smali_dirs))

    r_files = []
    for d in smali_dirs:
        base = os.path.join(DEC, d, "com", "hengye", "share")
        if os.path.isdir(base):
            for name in os.listdir(base):
                if name in ("R.smali", "BuildConfig.smali") or name.startswith("R$"):
                    r_files.append(os.path.join(d, "com/hengye/share", name))
    print("[smali] app 自身 R/BuildConfig smali：%s"
          % ("无（apktool 会在构建时按新 package 生成，无需替换）"
             if not r_files else r_files))

    # 额外：处理 gA.smali 里动态拼接的 com.wbp.sdk.WBPProvider.<id>
    #   const-string p0, "com.wbp.sdk.WBPProvider."
    #   new-instance v0, Ljava/lang/StringBuilder;
    #   invoke-virtual {v0, p0}, ...->append(Ljava/lang/String;)...
    #   const/16 p0, 0x3ec                     # = 1004
    #   invoke-virtual {v0, p0}, ...->append(I)...
    #   invoke-virtual {v0}, ...->toString()Ljava/lang/String;
    # 需要在 toString() 前再 append(".skin")，复用 append(I) 用过的寄存器
    # （该寄存器此刻已不再被使用），不新增 .locals。
    wbp_prefix = "com.wbp.sdk.WBPProvider."

    WBP_DYN_RE = re.compile(
        r'(invoke-virtual\s+\{(?P<sb>\w+),\s*(?P<ir>\w+)\},\s*'
        r'Ljava/lang/StringBuilder;->append\(I\)Ljava/lang/StringBuilder;\s*\n)'
        r'(?P<mid>(?:[^\n]*\n){0,4}?)'
        r'(?P<tail>\s*invoke-virtual\s+\{(?P=sb)\},\s*'
        r'Ljava/lang/StringBuilder;->toString\(\)Ljava/lang/String;)',
        re.S)

    def _wbp_dyn_repl(m):
        sb, ir = m.group("sb"), m.group("ir")
        inject = (
            '\n    const-string {ir}, ".skin"\n'
            '\n    invoke-virtual {{{sb}, {ir}}}, Ljava/lang/StringBuilder;->append'
            '(Ljava/lang/String;)Ljava/lang/StringBuilder;\n'
            '\n    move-result-object {ir}\n'.format(ir=ir, sb=sb)
        )
        return m.group(1) + m.group("mid") + inject + m.group("tail")

    def patch_wbp_dynamic(text):
        """只在包含 wbp_prefix 的 .method 块内做动态 authority 追加。"""
        if wbp_prefix not in text:
            return text, 0
        out = []
        pos = 0
        total = 0
        for mm in re.finditer(r'^\.method\b.*?^\.end method', text, re.S | re.M):
            block = mm.group(0)
            if wbp_prefix not in block:
                continue
            new_block, k = WBP_DYN_RE.subn(_wbp_dyn_repl, block)
            if k:
                out.append(text[pos:mm.start()])
                out.append(new_block)
                pos = mm.end()
                total += k
        out.append(text[pos:])
        return "".join(out), total

    changed_files = 0
    per_literal = {}
    for d in smali_dirs:
        root = os.path.join(DEC, d)
        for dirpath, _dirs, files in os.walk(root):
            for fn in files:
                if not fn.endswith(".smali"):
                    continue
                p = os.path.join(dirpath, fn)
                try:
                    text = read(p)
                except (UnicodeDecodeError, IOError):
                    continue
                if "com.hengye.share" not in text and "com.wbp.sdk" not in text:
                    continue
                local_changed = False

                def tok(m):
                    raw = m.group(0)
                    inner = raw[1:-1]
                    repl = SMALI_LITERALS.get(inner)
                    if repl is None:
                        return raw
                    per_literal[inner] = per_literal.get(inner, 0) + 1
                    return '"%s"' % repl

                new_text = STRING_TOKEN.sub(tok, text)

                # 动态拼接的 wbp authority（gA.smali）：
                #   "com.wbp.sdk.WBPProvider." + 0x3ec(1004)
                # 需要在 toString() 前再 append(".skin")
                if wbp_prefix in new_text:
                    new_text, k = patch_wbp_dynamic(new_text)
                    if k:
                        per_literal["<dynamic>" + wbp_prefix + "1004.skin>"] = k
                        print("[smali] %s：动态 wbp authority 追加 .skin x%d"
                              % (os.path.relpath(p, DEC), k))

                if new_text != text:
                    write(p, new_text)
                    changed_files += 1

    total_repl = sum(per_literal.values())
    for k in sorted(per_literal, key=lambda x: -per_literal[x]):
        print("[smali]   %-64s x%d" % (k, per_literal[k]))
    print("[smali] 改后：改动文件 %d 个，字面量替换 %d 处"
          % (changed_files, total_repl))
    return changed_files, total_repl


# ==================================================================== colors


def patch_colors():
    path = os.path.join(DEC, "res", "values", "colors.xml")
    if not os.path.isfile(path):
        print("[colors] 未找到 res/values/colors.xml，跳过")
        return 0
    text = read(path)
    add = []
    skipped = []
    for name, value in MIUIX_COLORS:
        if ('name="%s"' % name) in text:
            skipped.append(name)
            continue
        add.append('    <color name="%s">%s</color>' % (name, value))
    if not add:
        print("[colors] Miuix 色板已存在，跳过")
        return 0
    block = "\n".join(add) + "\n"
    idx = text.rfind("</resources>")
    if idx < 0:
        print("[colors] 未找到 </resources>，跳过")
        return 0
    text = text[:idx] + block + text[idx:]
    write(path, text)
    print("[colors] 新增 %d 个颜色：%s%s"
          % (len(add), ", ".join(n for n, _ in MIUIX_COLORS),
             ("；已存在跳过：%s" % ",".join(skipped)) if skipped else ""))
    return len(add)


# ==================================================================== styles

STYLE_RE = re.compile(r'<style\s+name="([^"]+)"([^>]*?)(?:/>|>(.*?)</style>)', re.S)


def patch_styles():
    path = os.path.join(DEC, "res", "values", "styles.xml")
    if not os.path.isfile(path):
        print("[styles] 未找到 res/values/styles.xml，跳过")
        return 0
    text = read(path)
    total = 0
    report = []

    def style_repl(m):
        nonlocal total
        name = m.group(1)
        head = m.group(2) or ""
        body = m.group(3)
        if body is None:
            return m.group(0)
        changed = []
        new_body = body
        for attr, value in ATTR_MAP.items():
            pat = re.compile(r'(<item name="%s">)([^<]*)(</item>)' % re.escape(attr))
            if not pat.search(new_body):
                continue
            new_body, k = pat.subn(lambda mm: mm.group(1) + value + mm.group(3),
                                   new_body)
            if k:
                changed.append("%s->%s" % (attr, value))
                total += k
        if changed:
            report.append((name, changed))
        return '<style name="%s"%s>%s</style>' % (name, head, new_body)

    new_text = STYLE_RE.sub(style_repl, text)
    if new_text != text:
        write(path, new_text)
    for name, changed in report:
        print("[styles]   %-6s %s" % (name, ", ".join(changed)))
    print("[styles] 改后：共替换 %d 个 attr item，涉及 %d 个 style"
          % (total, len(report)))
    return total


# ================================================================= drawables


def patch_drawables():
    ddir = os.path.join(DEC, "res", "drawable")
    ldir = os.path.join(DEC, "res", "layout")
    created = 0
    for fn, content in (("miuix_capsule_bg.xml", CAPSULE_DRAWABLE),
                        ("miuix_action_capsule_bg.xml", ACTION_CAPSULE_DRAWABLE)):
        if not os.path.isdir(ddir):
            print("[drawable] 未找到 res/drawable，跳过圆角")
            return created, 0
        p = os.path.join(ddir, fn)
        write(p, content)
        created += 1
        print("[drawable] 新增 res/drawable/%s" % fn)

    replaced = 0
    for lname, drawable in LAYOUT_DRAWABLE.items():
        p = os.path.join(ldir, lname)
        if not os.path.isfile(p):
            print("[drawable] 未找到 res/layout/%s，跳过" % lname)
            continue
        text = read(p)
        new_text, k = re.subn(r'android:background="@drawable/[^"]+"',
                              'android:background="@drawable/%s"' % drawable, text)
        if k:
            write(p, new_text)
            replaced += k
            print("[drawable] %s：替换 %d 处 background -> @drawable/%s"
                  % (lname, k, drawable))
        else:
            print("[drawable] %s：无 @drawable 背景引用，未替换（背景由代码绘制）"
                  % lname)
    return created, replaced


# ====================================================================== main


def main():
    if not os.path.isdir(DEC):
        print("decoded 目录不存在：%s" % DEC)
        return 2
    print("=== apply_miuix_skin.py ===")
    print("decoded: %s" % DEC)
    print("package 强制写入: %s" % NEW)
    n_pkg, n_auth, n_label = patch_manifest()
    n_files, n_lit = patch_smali()
    n_colors = patch_colors()
    n_styles = patch_styles()
    n_dcreated, n_dreplaced = patch_drawables()
    print("=== 汇总 ===")
    print("manifest: package 写入 %d / authorities 改写 %d / label %d"
          % (n_pkg, n_auth, n_label))
    print("smali: 文件 %d / 字面量 %d" % (n_files, n_lit))
    print("colors: 新增 %d" % n_colors)
    print("styles: attr item %d" % n_styles)
    print("drawable: 新增 %d / 引用替换 %d" % (n_dcreated, n_dreplaced))
    return 0


if __name__ == "__main__":
    sys.exit(main())
