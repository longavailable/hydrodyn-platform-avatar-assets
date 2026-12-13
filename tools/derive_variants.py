#!/usr/bin/env python3
"""从现有 VRMA 派生变体动作：换角度（侧面）、修走路腿部交叉。

不改原始第三方动作文件（授权链与 Mixamo 血缘见 MOTIONS-SW.md），派生出的副本
是"同一份数据 + 明确的骨骼变换"，随副本记在 DERIVED.md。变换只动 rotation 轨道：

- side：给 hips 每帧四元数左乘 Y 轴旋转（-90° = 面朝左）；整个人转向侧面。
  形象宿主在右下角，朝左才是朝画面中心；+90° 会让人背对画面中心，别用。不同角度算一个独立动作。
- walkfix：给左右大腿绕 Z 分别加一个小角，把正面看交叉的腿分开；角度由逐帧
  横向偏移扫描得出（不是目测），左右不对称：左腿是交叉的主因，需要更大修正。

VRMA 是 glTF 2.0 二进制：JSON chunk 描述 accessors，BIN chunk 存浮点。改写时只
替换目标 accessor 的浮点数据，其余字节原样保留，避免重新打包引入结构差异。
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANIM = ROOT / "anim"

# glTF 四元数分量顺序是 x,y,z,w。
def qmul(a: tuple[float, float, float, float],
         b: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qy(deg: float) -> tuple[float, float, float, float]:
    h = math.radians(deg) / 2
    return (0.0, math.sin(h), 0.0, math.cos(h))


def qz(deg: float) -> tuple[float, float, float, float]:
    h = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(h), math.cos(h))


def parse(path: Path) -> tuple[dict, bytes, bytes]:
    b = path.read_bytes()
    if b[:4] != b"glTF":
        raise SystemExit(f"不是 glTF/VRMA: {path}")
    clen = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + clen].decode("utf-8"))
    off = 20 + clen
    blen = struct.unpack_from("<I", b, off)[0]
    return j, b[:20 + clen], b[off + 8:off + 8 + blen]


def pack(j: dict, json_chunk: bytes, bin_chunk: bytes) -> bytes:
    # JSON chunk 要 4 字节对齐并补空格；BIN chunk 补 0。
    jb = json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    jb += b" " * ((-len(jb)) % 4)
    bb = bin_chunk + b"\x00" * ((-len(bin_chunk)) % 4)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    out = struct.pack("<4sII", b"glTF", 2, total)
    out += struct.pack("<I4s", len(jb), b"JSON") + jb
    out += struct.pack("<I4s", len(bb), b"BIN\x00") + bb
    return out


def node_index(j: dict, name: str) -> int | None:
    for i, n in enumerate(j.get("nodes", [])):
        if n.get("name") == name:
            return i
    return None


def rot_accessor(j: dict, node: int) -> int | None:
    for ch in j["animations"][0]["channels"]:
        t = ch.get("target", {})
        if t.get("node") == node and t.get("path") == "rotation":
            return j["animations"][0]["samplers"][ch["sampler"]]["output"]
    return None


def read_quats(j: dict, bin_chunk: bytes, acc_i: int) -> list[tuple[float, float, float, float]]:
    acc = j["accessors"][acc_i]
    bv = j["bufferViews"][acc["bufferView"]]
    start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"]
    return [struct.unpack_from("<4f", bin_chunk, start + 16 * i) for i in range(n)]


def write_quats(j: dict, bin_chunk: bytearray, acc_i: int,
                quats: list[tuple[float, float, float, float]]) -> None:
    acc = j["accessors"][acc_i]
    bv = j["bufferViews"][acc["bufferView"]]
    start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    for i, q in enumerate(quats):
        struct.pack_into("<4f", bin_chunk, start + 16 * i, *q)


def derive_side(src: Path, dst: Path, deg: float) -> None:
    j, _, bin_chunk = parse(src)
    node = node_index(j, "hips")
    acc = rot_accessor(j, node) if node is not None else None
    if acc is None:
        raise SystemExit(f"{src.name} 没有 hips rotation 轨道")
    turns = qy(deg)
    qs = read_quats(j, bin_chunk, acc)
    buf = bytearray(bin_chunk)
    write_quats(j, buf, acc, [qmul(turns, q) for q in qs])
    dst.write_bytes(pack(j, b"", bytes(buf)))


def derive_walkfix(src: Path, dst: Path, left_deg: float, right_deg: float) -> None:
    j, _, bin_chunk = parse(src)
    buf = bytearray(bin_chunk)
    # 原 Walk 逐帧量出来的横向偏移：左大腿平均 -0.116、右大腿 -0.007，
    # 左腿明显往中线交叉，右腿基本竖直。所以两边不能等量反向——那会把
    # 左腿的偏移从 0.116 放大到 0.233（实测：正面看更交叉，比原动作还差）。
    # 扫描 -12°..+12° 后取：左 +7°（偏移降到 0.070，均值≈0），右 -3°（略外展）。
    # 角度是绕 Z 的小角，顺时针为正；骨骼局部坐标以 VRM 归一化为准。
    for name, deg in (("leftUpperLeg", left_deg), ("rightUpperLeg", right_deg)):
        node = node_index(j, name)
        acc = rot_accessor(j, node) if node is not None else None
        if acc is None:
            continue
        turn = qz(deg)
        qs = read_quats(j, buf, acc)
        write_quats(j, buf, acc, [qmul(turn, q) for q in qs])
    dst.write_bytes(pack(j, b"", bytes(buf)))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--side", nargs=3, metavar=("SRC", "DST", "DEG"),
                    help="派生侧面变体：源 VRMA、目标 VRMA、旋转角（度）")
    ap.add_argument("--walkfix", nargs=4, metavar=("SRC", "DST", "LEFT_DEG", "RIGHT_DEG"),
                    help="修走路腿交叉：源 VRMA、目标 VRMA、左腿角度、右腿角度（度）")
    a = ap.parse_args(argv)
    if a.side:
        derive_side(Path(a.side[0]), Path(a.side[1]), float(a.side[2]))
        print(f"side -> {a.side[1]}")
    if a.walkfix:
        derive_walkfix(Path(a.walkfix[0]), Path(a.walkfix[1]),
                       float(a.walkfix[2]), float(a.walkfix[3]))
        print(f"walkfix -> {a.walkfix[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
