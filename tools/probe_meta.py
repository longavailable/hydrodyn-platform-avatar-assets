#!/usr/bin/env python3
"""扫描数字人资产目录，读出各自的许可元数据，输出事实表（不含文字说明）。

为什么单独一个仓库还要这个脚本
------------------------------
资产是从第三方拿的（CC0 / 商用 Allow / 再分发 Allow），许可是**写在 VRM 文件
内部**的，不是写在某个网页或者 README 里。凭记忆写清单，过半年就没人能复核
"这一版到底还是不是那个许可"。所以清单里每一条都要能由这个脚本当场重算出来：

    python tools/probe_meta.py            # 打到终端
    python tools/probe_meta.py --json     # 给 MANIFEST.json 用

`ASSETS.md` 写**人话**（来源、谁做的、我们改了没有），本脚本只负责事实
（文件、字节数、sha256、文件内声明的 license）。两者分开维护，免得改一处
就得同步另一处，最后对不上。
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: VRM 0.x 与 1.0 的 meta 字段名不同，且 0.x 那套字段名本身就把 Usage 拼成了
#: "Ussage"（规范里的历史包袱），照抄才能读到值。
V0_FIELDS = ("title", "author", "contactInformation", "reference", "version",
             "licenseName", "otherLicenseUrl", "otherPermissionUrl",
             "allowedUserName", "violentUssageName", "sexualUssageName",
             "commercialUssageName")
V1_FIELDS = ("name", "authors", "contactInformation", "reference", "version",
             "licenseUrl", "avatarPermission", "allowExcessivelyViolentUsage",
             "allowExcessivelySexualUsage", "commercialUsage",
             "allowPoliticalOrReligiousUsage", "allowAntisocialOrHateUsage",
             "creditNotation", "allowRedistribution", "modification")


def gltf_json(path: Path) -> dict:
    """从 .glb/.vrm 里取出 JSON chunk（magic 'glTF'，chunk type 'JSON'）。"""
    data = path.read_bytes()
    if len(data) < 12 or struct.unpack("<I", data[:4])[0] != 0x46546C67:
        raise ValueError("不是 GLB 容器")
    off = 12
    while off + 8 <= len(data):
        ln, kind = struct.unpack("<II", data[off:off + 8])
        if kind == 0x4E4F534A:                      # 'JSON'
            return json.loads(data[off + 8:off + 8 + ln].decode("utf-8"))
        off += 8 + ln + ((4 - ln % 4) % 4)
    raise ValueError("没有 JSON chunk")


def meta_of(g: dict) -> tuple[str, dict]:
    ext = g.get("extensions") or {}
    v1 = (ext.get("VRMC_vrm") or {}).get("meta")
    if v1:
        return "VRM 1.0", {k: v1[k] for k in V1_FIELDS if k in v1}
    v0 = ((ext.get("VRM") or {}).get("meta")
          or (ext.get("VRM") or {}).get("extensions", {}).get("meta"))
    if v0:
        return "VRM 0.x", {k: v0[k] for k in V0_FIELDS if k in v0}
    return "", {}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def scan() -> list[dict]:
    """递归扫资产目录。

    子目录是必需的：动作按授权分成 anim/（MIT）、anim/sw/（Shapeweld）、
    anim/sw/（第三方动作），只扫一层会让它们从清单里凭空消失 ——
    清单是「能不能举证」的唯一凭据，漏项比漏文件严重。
    """
    out = []
    for rel in ("models", "anim", "thumbs", "unused"):
        d = ROOT / rel
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in (".vrm", ".vrma", ".glb", ".png"):
                continue
            row = {"path": p.relative_to(ROOT).as_posix(),
                   "bytes": p.stat().st_size,
                   "sha256": sha256(p)}
            if p.suffix.lower() in (".vrm", ".vrma", ".glb"):
                try:
                    g = gltf_json(p)
                    spec, meta = meta_of(g)
                    row["generator"] = (g.get("asset") or {}).get("generator", "")
                    row["spec"] = spec
                    row["meta"] = meta
                    row["animations"] = len(g.get("animations") or [])
                except Exception as exc:            # noqa: BLE001
                    row["error"] = f"{type(exc).__name__}: {exc}"
            out.append(row)
    return out


def main(argv: list[str]) -> int:
    rows = scan()
    if "--json" in argv:
        json.dump(rows, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 0
    for r in rows:
        mb = r["bytes"] / 1048576
        head = f"{r['path']:<34} {mb:7.2f}MB"
        if "meta" not in r:
            print(f"{head}  (图片 / 无元数据)")
            continue
        m = r["meta"]
        lic = m.get("licenseName") or m.get("licenseUrl") or "(未声明)"
        title = m.get("title") or m.get("name") or "(无标题)"
        print(f"{head}  {r['spec']:<8} {lic:<28} {title}")
        extra = {k: v for k, v in m.items()
                 if k not in ("licenseName", "licenseUrl", "title", "name") and v not in ("", None)}
        if extra:
            print(" " * 12 + "  " + json.dumps(extra, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
