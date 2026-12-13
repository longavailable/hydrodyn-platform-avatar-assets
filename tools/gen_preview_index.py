#!/usr/bin/env python3
"""为 preview/ 生成动作索引：时长、轨道数、以及"到底动了几根骨"。

为什么需要这个脚本
------------------
预览页要在**不逐个加载**的前提下把动作清单列全（26 个 VRMA 加起来十几 MB，
进页面先全下完再渲染等于让人干等）。但只有加载了才知道时长，所以在这里
离线算好，页面读 `preview/anim-index.json` 即可。

"动骨数"是这份索引的重点：文件名不等于内容 —— shapeweld 的 `catwalk.vrma`
听着是走秀，实际只有 head 转 21°、19 根骨微动；`idle.vrma` 听着是待机，
实际全身只有 19 根手指骨在抖 9°。这类"名字唬人、身体不动"的片段直接接到
数字人身上就是**站在那儿不动**，光看文件名会误判。判据统一为：
某骨旋转四元数全程最大转角 > 3° 才算"动了"。

    python tools/gen_preview_index.py            # 写 preview/anim-index.json
    python tools/gen_preview_index.py --check    # 只比对，不写；有差异退出码 1
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "preview" / "anim-index.json"

CT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2),
      5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

#: 转角门槛，单位度。低于它的骨骼算静止 —— 手指的毫米级抖动、1° 的呼吸起伏
#: 都过不了这一关，正是我们要滤掉的那类"看着有动作、实际站着不动"。
MOVE_DEG = 3.0

#: 首帧相对 rest 的偏移门槛。VRMA 的 normalized bone rest 是 identity，所以
#: 首帧四元数离 identity 多远 = 这个姿势离开 T-pose 多远。两个维度都要看：
#: `tools/make_motion.py` 生成的动作是**整段保持一个偏移姿态**（腹前轻握、
#: 自然垂手），时间上几乎不变（moving 很小）但 pose 很大 —— 只看 moving
#: 会把它们误判成"没动"。
POSE_DEG = 10.0


def load_glb(path: Path) -> tuple[dict, bytes]:
    b = path.read_bytes()
    magic, _ver, total = struct.unpack_from("<III", b, 0)
    if magic != 0x46546C67:
        raise ValueError(f"{path}: 不是 GLB")
    off, js, bink = 12, None, None
    while off < total:
        clen, ctype = struct.unpack_from("<II", b, off)
        off += 8
        chunk = b[off:off + clen]
        off += clen
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            bink = chunk
    if js is None or bink is None:
        raise ValueError(f"{path}: 缺 JSON 或 BIN chunk")
    return js, bink


def read_accessor(g: dict, bink: bytes, i: int) -> list[tuple]:
    a = g["accessors"][i]
    bv = g["bufferViews"][a["bufferView"]]
    fmt, sz = CT[a["componentType"]]
    n = NC[a["type"]]
    base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or sz * n
    return [struct.unpack_from("<" + fmt * n, bink, base + k * stride)
            for k in range(a["count"])]


def quat_deg(q1: tuple, q2: tuple) -> float:
    d = abs(sum(x * y for x, y in zip(q1, q2)))
    return 2.0 * math.degrees(math.acos(min(1.0, d)))


def rest_deg(q: tuple) -> float:
    """四元数离 identity 的转角：normalized bone 的 rest 就是 identity。"""
    w = abs(q[3]) if len(q) == 4 else 1.0
    return 2.0 * math.degrees(math.acos(min(1.0, w)))


def probe(path: Path) -> dict:
    g, bink = load_glb(path)
    anims = g.get("animations") or []
    if not anims:
        return {"dur": 0.0, "tracks": 0, "moving": 0,
                "top": [], "err": "文件内没有 animation"}
    an = anims[0]
    dur = 0.0
    for s in an["samplers"]:
        keys = read_accessor(g, bink, s["input"])
        if keys:
            dur = max(dur, keys[-1][0])

    moving: list[tuple[float, str]] = []
    posed: list[tuple[float, str]] = []
    # 根位移分水平/竖直两栏：水平（x/z）大 = 会**走出画面**（Samba 横移 1.13 m、
    # RunFlip 纵移 1.8 m，要接入得先剔掉 hips 平移轨道）；竖直（y）大是蹲下/起跳/
    # 鞠躬前倾这类**正常**动作（Bow 前倾 0.36 m 是对的）。混成一栏会把正常动作报警。
    root_h = 0.0
    root_v = 0.0
    for ch in an["channels"]:
        if ch["target"]["path"] != "rotation":
            continue
        q = read_accessor(g, bink, an["samplers"][ch["sampler"]]["output"])
        if len(q) < 2:
            continue
        node = g["nodes"][ch["target"]["node"]]
        name = node.get("name", f"n{ch['target']['node']}")
        amp = max(quat_deg(q[0], x) for x in q[1:])
        if amp > MOVE_DEG:
            moving.append((amp, name))
        dev = rest_deg(q[0])
        if dev > POSE_DEG:
            posed.append((dev, name))

    for ch in an["channels"]:
        if ch["target"]["path"] != "translation":
            continue
        if "ips" not in g["nodes"][ch["target"]["node"]].get("name", ""):
            continue
        t = read_accessor(g, bink, an["samplers"][ch["sampler"]]["output"])
        if len(t) < 2:
            continue
        rng = [max(x[i] for x in t) - min(x[i] for x in t) for i in range(3)]
        root_h = max(rng[0], rng[2])
        root_v = rng[1]
    moving.sort(reverse=True)
    posed.sort(reverse=True)

    # VRM 0.x 的骨名带 Normalized_J_Bip_ 前缀，1.0 是 humanoid 名。统一去掉前缀，
    # 免得页面上同一个"右小臂"在两个模型下显示成两个名字。
    def bare(n: str) -> str:
        return n.replace("Normalized_J_Bip_", "")

    return {
        "dur": round(dur, 3),
        "tracks": len(an["channels"]),
        "moving": len(moving),
        "pose": len(posed),
        "rootH": round(root_h, 3),
        "rootV": round(root_v, 3),
        "top": [[round(a, 1), bare(n)] for a, n in moving[:4]],
        "topPose": [[round(a, 1), bare(n)] for a, n in posed[:4]],
    }


def build() -> dict:
    man = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    out: dict[str, dict] = {}
    for ent in man:
        p = ent["path"]
        if not p.endswith(".vrma"):
            continue
        f = ROOT / p
        if not f.exists():
            continue
        row = probe(f)
        row["bytes"] = ent["bytes"]
        out[p] = row
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只比对不写；有差异退出码 1")
    args = ap.parse_args(argv[1:])

    data = build()
    txt = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if args.check:
        old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if old != txt:
            print(f"FAIL {OUT.relative_to(ROOT)} 与实测不一致，重跑无 --check 版本")
            return 1
        print(f"OK {len(data)} 条动作索引一致")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(txt, encoding="utf-8")
    # 只按 moving 报警：moving 小但 pose 大的（自制动作）是"整段保持一个姿态"，
    # 属预期，不是缺陷；两个都小才是真的站着不动。
    weak = [k for k, v in data.items()
            if v.get("moving", 0) < 10 and v.get("pose", 0) < 10]
    print(f"{len(data)} 条 -> {OUT.relative_to(ROOT)}")
    if weak:
        print("动骨与姿态都很小（接上去基本等于站着不动）:")
        for k in weak:
            v = data[k]
            print(f"  {k:32s} 动 {v['moving']:2d}  姿 {v['pose']:2d}  {v['dur']:5.2f}s")
    far = sorted(((v.get("rootH", 0), k) for k, v in data.items() if v.get("rootH", 0) > 0.10),
                 reverse=True)
    if far:
        print("水平根位移 > 10 cm（跳舞/翻滚类必须剔掉 hips 平移才能用；"
              "鞠躬前倾这类是动作本身的一部分，不用改）：")
        for r, k in far:
            print(f"  {k:32s} {r:5.2f} m")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
