#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Share v3.9.6 Miuix 皮肤 + 改包名共存补丁（阶段 B 第 1 步）。

在 apktool 解包工程上执行：
  1. AndroidManifest.xml：package 改名 + authorities 改名 + application label
  2. smali：同步硬编码的 authorities / 包名字符串（仅限白名单字面量，不动类引用）
  3. res/values/colors.xml：追加 Miuix 色板
  4. res/values/styles.xml：a3a/a3d/a3n/a3o/a3p/a2y/a30/a32 换成 Miuix 色
  5. res/drawable：新增两个胶囊圆角 shape，并替换 b5/b6/b7/rh 的 @drawable 背景引用

只做文本级修改，不改任何 smali 类路径（业务类仍为 com/hengye/share/...）。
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

AUTHORITY_ATTRS = ("android:authorities",)

# 仅改这些字面量（都是运行时字符串，不是类名）
SMALI_LITERALS = {
    "com.hengye.share": NEW,
    "com.hengye.share.fileProvider": NEW + ".fileProvider",
    "com.hengye.share.model.ShareWeiboProvider": NEW + ".model.ShareWeiboProvider",
    "content://com.hengye.share.model.ShareWeiboProvider/":
        "content://" + NEW + ".model.ShareWeiboProvider/",
    # 注意：字面量 "com.hengye.share."（smali/Rb.smali）用于拼接业务类全名
    # （ComponentName(ctx, "com.hengye.share." + cls)），类路径不变，故不替换。
    "com.hengye.share:tools": NEW + ":tools",
    "app_webview_com.hengye.share:tools": "app_webview_" + NEW + ":tools",
    "android.resource://com.hengye.share/": "android.resource://" + NEW + "/",
    "Android/data/com.hengye.share/.UTSystemConfig":
        "Android/data/" + NEW + "/.UTSystemConfig",
    "Android/data/com.hengye.share/.DataStorage":
        "Android/data/" + NEW + "/.DataStorage",
    "/Android/data/com.hengye.share/.UTSystemConfig/Global/Alvin2.xml":
        "/Android/data/" + NEW + "/.UTSystemConfig/Global/Alvin2.xml",
}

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


def patch_manifest():
    path = os.path.join(DEC, "AndroidManifest.xml")
    if not os.path.isfile(path):
        print("[manifest] 未找到 AndroidManifest.xml，跳过")
        return 0, 0, 0
    text = read(path)
    before_pkg = len(re.findall(r'package="%s"' % re.escape(OLD), text))
    before_auth = len(re.findall(r'android:authorities="%s[."]' % re.escape(OLD), text))
    print("[manifest] 改前：package 命中 %d，authorities 命中 %d" % (before_pkg, before_auth))

    text, n_pkg = re.subn(r'package="%s"' % re.escape(OLD),
                          'package="%s"' % NEW, text)

    def auth_repl(m):
        return 'android:authorities="%s%s"' % (NEW, m.group(1))

    text, n_auth = re.subn(r'android:authorities="%s([."][^"]*)"' % re.escape(OLD),
                           auth_repl, text)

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
    print("[manifest] 改后：package 替换 %d 处，authorities 替换 %d 处，label 替换 %d 处"
          % (n_pkg, n_auth, n_label))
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
                if name == "R.smali" or name.startswith("R$") or name == "BuildConfig.smali":
                    r_files.append(os.path.join(d, "com/hengye/share", name))
    print("[smali] app 自身 R/BuildConfig smali：%s"
          % ("无（apktool 会在构建时按新 package 生成，无需替换）" if not r_files else r_files))

    changed_files = 0
    total_repl = 0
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
                if OLD not in text:
                    continue
                local = 0

                def tok(m):
                    raw = m.group(0)
                    inner = raw[1:-1]
                    repl = SMALI_LITERALS.get(inner)
                    if repl is None:
                        return raw
                    per_literal[inner] = per_literal.get(inner, 0) + 1
                    return '"%s"' % repl

                new_text = STRING_TOKEN.sub(tok, text)
                if new_text != text:
                    write(p, new_text)
                    changed_files += 1
    total_repl = sum(per_literal.values())
    for k in sorted(per_literal, key=lambda x: -per_literal[x]):
        print("[smali]   %-60s x%d" % (k, per_literal[k]))
    print("[smali] 改后：改动文件 %d 个，字面量替换 %d 处" % (changed_files, total_repl))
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
            new_body, k = pat.subn(lambda mm: mm.group(1) + value + mm.group(3), new_body)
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
    print("[styles] 改后：共替换 %d 个 attr item，涉及 %d 个 style" % (total, len(report)))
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
            print("[drawable] %s：无 @drawable 背景引用，未替换（背景由代码绘制）" % lname)
    return created, replaced


# ====================================================================== main


def main():
    if not os.path.isdir(DEC):
        print("decoded 目录不存在：%s" % DEC)
        return 2
    print("=== apply_miuix_skin.py ===")
    print("decoded: %s" % DEC)
    print("package: %s -> %s" % (OLD, NEW))
    n_pkg, n_auth, n_label = patch_manifest()
    n_files, n_lit = patch_smali()
    n_colors = patch_colors()
    n_styles = patch_styles()
    n_dcreated, n_dreplaced = patch_drawables()
    print("=== 汇总 ===")
    print("manifest: package %d / authorities %d / label %d" % (n_pkg, n_auth, n_label))
    print("smali: 文件 %d / 字面量 %d" % (n_files, n_lit))
    print("colors: 新增 %d" % n_colors)
    print("styles: attr item %d" % n_styles)
    print("drawable: 新增 %d / 引用替换 %d" % (n_dcreated, n_dreplaced))
    return 0


if __name__ == "__main__":
    sys.exit(main())
