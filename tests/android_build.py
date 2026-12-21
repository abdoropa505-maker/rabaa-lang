#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بناء برامج النحو لمِعمار أندرويد بمترجم الـNDK.

البناء بس: بيتأكد إن الناتج ملف ELF للمِعمار المطلوب، ومش بيشغّله.
التشغيل بيحصل على محاكي أندرويد في سير الاختبارات.

    python3 tests/android_build.py --ndk "$ANDROID_NDK_HOME" \
        --abi arm64-v8a --api 21 --out out
"""
import argparse
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
EXAMPLES = os.path.join(ROOT, "examples")

# المِعمار: (بادئة الهدف في NDK، رقم e_machine في ELF)
ABIS = {
    "arm64-v8a": ("aarch64-linux-android", 183),
    "x86_64": ("x86_64-linux-android", 62),
}
HOSTS = ("linux-x86_64", "darwin-x86_64", "windows-x86_64")


def clang_for(ndk, abi, api):
    """مسار clang بتاع الـNDK للهدف ده."""
    prefix = ABIS[abi][0]
    for host in HOSTS:
        base = os.path.join(ndk, "toolchains", "llvm", "prebuilt", host, "bin")
        for name in ("%s%d-clang" % (prefix, api), "%s%d-clang.cmd" % (prefix, api)):
            path = os.path.join(base, name)
            if os.path.exists(path):
                return path
    raise SystemExit("مفيش clang لأندرويد جوه الـNDK: %s" % ndk)


def elf_machine(path):
    """رقم e_machine من رأس ELF، أو None لو الملف مش ELF."""
    with open(path, "rb") as f:
        head = f.read(20)
    if len(head) < 20 or head[:4] != b"\x7fELF":
        return None
    order = "<" if head[5] == 1 else ">"
    return struct.unpack(order + "H", head[18:20])[0]


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ndk", required=True, help="مسار الـNDK (ANDROID_NDK_HOME)")
    ap.add_argument("--abi", required=True, choices=sorted(ABIS))
    ap.add_argument("--api", type=int, default=21, help="أقل إصدار أندرويد (API)")
    ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    ap.add_argument("--static", action="store_true",
                    help="ربط ثابت: الملف بيشتغل من غير مكتبات أندرويد")
    ap.add_argument("programs", nargs="*", default=["01_hello", "02_variables"])
    args = ap.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    cc = clang_for(args.ndk, args.abi, args.api)
    if args.static:
        # clang بياخد -static، والمترجم في lang.py بياخد مسار مترجم واحد،
        # فبنلفّه في سكربت صغير بيضيف الفلاج.
        wrapper = os.path.join(args.out, "cc_static.sh")
        with open(wrapper, "w", encoding="utf-8") as f:
            f.write('#!/bin/sh\nexec "%s" -static "$@"\n' % cc)
        os.chmod(wrapper, 0o755)
        cc = wrapper
    want = ABIS[args.abi][1]
    failed = []
    for name in args.programs:
        src = os.path.join(EXAMPLES, name + ".lang")
        suffix = "_static" if args.static else ""
        exe = os.path.join(args.out, "%s_%s%s" % (name, args.abi, suffix))
        cmd = [sys.executable, LANG, "build", "--no-c", "--cc", cc,
               "--out", exe, src]
        print("== %s → %s" % (name, exe))
        print("   " + " ".join(cmd))
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout).strip().splitlines()
            failed.append("%s: البناء فشل — %s" % (name, (tail or [""])[-1][:200]))
            continue
        machine = elf_machine(exe)
        if machine != want:
            failed.append("%s: الملف مش ELF للمِعمار %s (e_machine=%r)"
                          % (name, args.abi, machine))
            continue
        print("   ELF ok · e_machine=%d · %d بايت"
              % (machine, os.path.getsize(exe)))

    if failed:
        print("المجموع: %d برنامج، %d فشل" % (len(args.programs), len(failed)))
        for line in failed:
            print("FAIL " + line)
        return 1
    print("المجموع: %d برنامج، كله اتبنى للمِعمار %s (API %d)"
          % (len(args.programs), args.abi, args.api))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
