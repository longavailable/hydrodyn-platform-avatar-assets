#!/usr/bin/env python3
"""程序化生成 VRMA 动作（自制，不含任何第三方动作数据）。

为什么要自己生成
----------------
VRoid Hub 模型页上的动作是 hub 官方 motion pack，属 pixiv 的服务内容，没有可商用/
可再分发的许可；另外 VRMA 规范本身不带 license 字段，抓下来的文件将来无法举证。
所以平台的动作库只放两种：上游明确 MIT/CC0 的（现有 11 个），或**本脚本生成**的。
本脚本只用「关节角度曲线」描述动作，全部数据由代码算出来，权属清晰。

坐标系约定（关键）
------------------
VRMA 播放走 three-vrm 的 `createVRMAnimationClip`：它把每个关键帧四元数**直接**写进
humanoid 的 normalized bone，不做 rest 差异补偿。normalized bone 的 rest rotation 是
identity、父链也是 identity，所以键值就是「世界轴上的局部旋转」，语义如下：

- 模型面朝 **+Z**，模型自身左侧 = **+X**（LeftUpperArm 的 rest 方向即 +X）
- 手臂 rest 是水平伸出（T-pose）。左臂绕 **Z 负角**放下（+X → -Y）；
  右臂镜像（rest 沿 -X）绕 **Z 正角**放下。左右镜像 = X 角相同、Y/Z 角取反。
- 抬头/低头绕 X（正角低头，因为 +Y → +Z 即向前倾）；转头绕 Y；侧倾绕 Z。

VRM 0.x 模型（面朝 -Z）由 loader 自动做 x/z 取反，所以本脚本只按 1.0 约定写一份。

用法
----
    python tools/make_motion.py                  # 列出预设
    python tools/make_motion.py --diag <dir>     # 生成单骨骼诊断动作（验坐标轴用）
    python tools/make_motion.py --all            # 生成全部预设到 anim/
    python tools/make_motion.py Waiting Liked    # 只生成指定预设
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANIM = ROOT / "anim"
TEMPLATE = ANIM / "Relax.vrma"        # 唯一用途：取骨架（nodes/扩展），动画数据一律重算
FPS = 30

#: 参与动画的全部 humanoid 骨骼（顺序固定，输出稳定可 diff）。
BONES = [
    "hips", "spine", "chest", "neck", "head",
    "leftShoulder", "leftUpperArm", "leftLowerArm", "leftHand",
    "rightShoulder", "rightUpperArm", "rightLowerArm", "rightHand",
    "leftUpperLeg", "leftLowerLeg", "leftFoot", "leftToes",
    "rightUpperLeg", "rightLowerLeg", "rightFoot", "rightToes",
    "leftThumbMetacarpal", "leftThumbProximal", "leftThumbDistal",
    "leftIndexProximal", "leftIndexIntermediate", "leftIndexDistal",
    "leftMiddleProximal", "leftMiddleIntermediate", "leftMiddleDistal",
    "leftRingProximal", "leftRingIntermediate", "leftRingDistal",
    "leftLittleProximal", "leftLittleIntermediate", "leftLittleDistal",
    "rightThumbMetacarpal", "rightThumbProximal", "rightThumbDistal",
    "rightIndexProximal", "rightIndexIntermediate", "rightIndexDistal",
    "rightMiddleProximal", "rightMiddleIntermediate", "rightMiddleDistal",
    "rightRingProximal", "rightRingIntermediate", "rightRingDistal",
    "rightLittleProximal", "rightLittleIntermediate", "rightLittleDistal",
]


# --------------------------------------------------------------------------- 四元数
def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def qaxis(axis: str, deg: float):
    h = math.radians(deg) / 2.0
    s, c = math.sin(h), math.cos(h)
    return {"x": (s, 0.0, 0.0, c), "y": (0.0, s, 0.0, c), "z": (0.0, 0.0, s, c)}[axis]


def qeuler(rx: float, ry: float, rz: float):
    """R = Rz(rz) * Ry(ry) * Rx(rx)。单轴使用时等同于 qaxis。"""
    return qmul(qmul(qaxis("z", rz), qaxis("y", ry)), qaxis("x", rx))


def qnorm(q):
    n = math.sqrt(sum(v * v for v in q)) or 1.0
    return tuple(v / n for v in q)


# --------------------------------------------------------------------------- 骨架
def skeleton() -> dict:
    """读模板的骨架（不动它的动画数据）。"""
    b = TEMPLATE.read_bytes()
    clen, _ = struct.unpack("<I4s", b[12:20])
    j = json.loads(b[20:20 + clen].decode("utf-8"))
    hum = j["extensions"]["VRMC_vrm_animation"]["humanoid"]
    node_of = {k: v["node"] for k, v in hum["humanBones"].items()}
    missing = [n for n in BONES if n not in node_of]
    if missing:
        raise SystemExit(f"模板骨架缺骨骼: {missing}")
    hips = j["nodes"][node_of["hips"]].get("translation") or [0.0, 0.9, 0.0]
    return {
        "nodes": j["nodes"],                 # 只取 name/translation/children
        "humanBones": {k: {"node": v} for k, v in node_of.items()},
        "hips": [float(v) for v in hips],
    }


# --------------------------------------------------------------------------- 烘焙
def bake(pose_fn, length: float, extra=None) -> dict:
    """把 pose_fn(t) 烘焙成逐帧四元数。

    pose_fn(t) -> {bone: (rx, ry, rz)}；未出现的骨骼视为 identity。
    extra(t)   -> (x, y, z) hips 平移偏移（米，模板尺度）。
    """
    frames = max(2, int(round(length * FPS)) + 1)
    rot: dict[str, list] = {b: [] for b in BONES}
    loc: list = []
    for i in range(frames):
        t = length * i / (frames - 1)
        p = pose_fn(t)
        for b in BONES:
            e = p.get(b) or (0.0, 0.0, 0.0)
            rot[b].append(qnorm(qeuler(*e)))
        loc.append(extra(t) if extra else (0.0, 0.0, 0.0))
    times = [length * i / (frames - 1) for i in range(frames)]
    return {"times": times, "rot": rot, "loc": loc}


def is_still(vals, eps=1e-6) -> bool:
    first = vals[0]
    return all(abs(a - b) <= eps for v in vals for a, b in zip(v, first))


# --------------------------------------------------------------------------- 打包
def build_glb(anim_name: str, baked: dict, sk: dict) -> bytes:
    """按 glTF 2.0 二进制容器写 VRMA。

    静止骨骼压成 2 帧（首尾同值）—— 全套骨骼都要出 track，否则跟上一个动作
    crossFade 时这些骨骼会停在上一个动作的姿态上（clip 没 track 就不参与混合）。
    """
    times = baked["times"]
    hips_rest = sk["hips"]

    bin_parts: list[bytes] = []
    views: list[dict] = []
    accessors: list[dict] = []
    offset = 0

    def push(data: bytes, target=None) -> int:
        nonlocal offset
        while offset % 4:
            bin_parts.append(b"\x00")
            offset += 1
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target:
            view["target"] = target
        views.append(view)
        bin_parts.append(data)
        offset += len(data)
        return len(views) - 1

    def acc_floats(vals, type_, with_range=False) -> int:
        fmt = "<%df" % len(vals)
        data = struct.pack(fmt, *vals)
        bv = push(data)
        acc = {"bufferView": bv, "byteOffset": 0, "componentType": 5126,
               "count": len(vals) // {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[type_],
               "type": type_}
        if with_range and type_ == "SCALAR":
            acc["min"] = [min(vals)]
            acc["max"] = [max(vals)]
        accessors.append(acc)
        return len(accessors) - 1

    # 时间轴：动态骨骼共用完整网格，静止骨骼共用 2 帧网格。
    t_full = acc_floats(times, "SCALAR", with_range=True)
    t_short = acc_floats([times[0], times[-1]], "SCALAR", with_range=True)

    def pack_quats(seq):
        out = []
        for q in seq:
            out.extend(q)
        return out

    def pack_vec3(seq):
        out = []
        for v in seq:
            out.extend(v)
        return out

    chans = []
    samplers = []
    node_of = {k: v["node"] for k, v in sk["humanBones"].items()}

    hips_loc = [(hips_rest[0] + d[0], hips_rest[1] + d[1], hips_rest[2] + d[2])
                for d in baked["loc"]]
    still_loc = is_still(hips_loc)
    seq = [hips_loc[0], hips_loc[-1]] if still_loc else hips_loc
    samplers.append({"input": t_short if still_loc else t_full,
                     "interpolation": "LINEAR",
                     "output": acc_floats(pack_vec3(seq), "VEC3")})
    chans.append({"sampler": len(samplers) - 1,
                  "target": {"node": node_of["hips"], "path": "translation"}})

    for bone in BONES:
        vals = baked["rot"][bone]
        still = is_still(vals)
        seq = [vals[0], vals[-1]] if still else vals
        samplers.append({"input": t_short if still else t_full,
                         "interpolation": "LINEAR",
                         "output": acc_floats(pack_quats(seq), "VEC4")})
        chans.append({"sampler": len(samplers) - 1,
                      "target": {"node": node_of[bone], "path": "rotation"}})

    gltf = {
        "asset": {"version": "2.0", "generator": "hydrodyn make_motion.py"},
        "extensionsUsed": ["VRMC_vrm_animation"],
        "extensions": {"VRMC_vrm_animation": {
            "specVersion": "1.0",
            "humanoid": {"humanBones": sk["humanBones"]},
        }},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": sk["nodes"],
        "animations": [{"name": anim_name, "channels": chans, "samplers": samplers}],
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": offset}],
    }

    jb = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    jb += b" " * ((4 - len(jb) % 4) % 4)
    bb = b"".join(bin_parts)
    bb += b"\x00" * ((4 - len(bb) % 4) % 4)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    return b"".join([
        b"glTF", struct.pack("<II", 2, total),
        struct.pack("<I4s", len(jb), b"JSON"), jb,
        struct.pack("<I4s", len(bb), b"BIN\x00"), bb,
    ])


# --------------------------------------------------------------------------- 姿态工具
def limb(side: str, upper, lower, hand=(0.0, 0.0, 0.0), shoulder=(0.0, 0.0, 0.0)):
    """一条手臂三节的角度。upper/lower/hand 各为 (rx, ry, rz) 弧度制角度（世界轴）。"""
    m = 1.0 if side == "left" else -1.0     # 镜像：X 角相同，Y/Z 取反

    def mir(e):
        return (e[0], e[1] * m, e[2] * m)

    s = f"{side}Shoulder"
    return {s: mir(shoulder), f"{side}UpperArm": mir(upper),
            f"{side}LowerArm": mir(lower), f"{side}Hand": mir(hand)}


def rest_arms():
    """自然垂手：上臂放下 ~72°，前臂内收一点，手指自然微屈。"""
    out = {}
    out.update(limb("left",
                    upper=(3, -5, -72), lower=(0, -4, 10), hand=(0, 0, 4),
                    shoulder=(0, 0, -5)))
    out.update(limb("right",
                    upper=(3, -5, -72), lower=(0, -4, 10), hand=(0, 0, 4),
                    shoulder=(0, 0, -5)))
    return out


def finger_curl(amount: float) -> dict:
    """手指微屈（amount 0~1）。手指链沿局部 Z 收，负角即向掌心。"""
    out = {}
    a = -42.0 * amount          # 近节：小于 20° 在 260px 的浮层里看不出屈指，等于没做
    b = -52.0 * amount          # 中/远节
    for side in ("left", "right"):
        m = 1.0 if side == "left" else -1.0
        out[f"{side}ThumbProximal"] = (0, 0, a * 0.6 * m)
        out[f"{side}ThumbDistal"] = (0, 0, b * 0.6 * m)
        for f in ("Index", "Middle", "Ring", "Little"):
            out[f"{side}{f}Proximal"] = (0, 0, a * m)
            out[f"{side}{f}Intermediate"] = (0, 0, b * m)
            out[f"{side}{f}Distal"] = (0, 0, b * 0.7 * m)
    return out


def smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def window(u: float, a: float, b: float, fade: float) -> float:
    """[a,b] 区间内的梯形包络（两端各 fade 长度淡入淡出）。"""
    return smooth((u - a) / fade) * (1.0 - smooth((u - (b - fade)) / fade))


# --------------------------------------------------------------------------- 预设动作
def pose_waiting(T):
    """等待：呼吸 + 重心缓慢左右转移 + 头部轻微打量。周期 6s，首尾闭合。"""
    def f(t):
        u = t / T
        w = 2 * math.pi * u
        breath = math.sin(w)
        sway = math.sin(w)
        look = math.sin(2 * math.pi * u + 1.1)
        p = rest_arms()
        p.update(finger_curl(0.55))
        p["chest"] = (1.4 * breath, 0, 0.6 * sway)
        p["spine"] = (-0.7 * breath, 0.8 * sway, 0.5 * sway)
        p["hips"] = (0, -1.1 * sway, 0.9 * sway)
        p["neck"] = (-0.8 * breath, 2.2 * look, 0)
        p["head"] = (0.6 * math.sin(w + 0.6), 3.0 * look, -1.2 * sway)
        # 手臂随呼吸轻微起伏，避免像雕塑
        for side in ("left", "right"):
            p.update(limb(side,
                          upper=(3 - 1.2 * breath, -5 + 1.0 * sway, -72 + 0.8 * breath),
                          lower=(0, -4, 10), hand=(0, 0, 4),
                          shoulder=(0, 0, -5)))
        return p

    def loc(t):
        w = 2 * math.pi * t / T
        return (0.013 * math.sin(w), 0.004 * (math.sin(w) ** 2), 0.0)

    return f, loc


def pose_appearing(T):
    """登场：抬手打招呼→摆两下手腕→放下。包络两端都回到垂手，循环播放才不跳。"""
    def f(t):
        u = min(1.0, max(0.0, t / T))
        e = window(u, 0.0, 1.0, 0.20)                 # 起落各 20% 时间
        wave = math.sin(2 * math.pi * 1.6 * max(0.0, u - 0.18)) * window(u, 0.18, 0.84, 0.12)
        p = rest_arms()
        p.update(finger_curl(0.35))
        # 右臂抬到斜上 68°（rz: -72 垂手 → +68 - 72 ... 见下），腕部左右摆
        p.update(limb("right",
                      upper=(6 - 4 * e, -26 - 7 * wave, -72 + 140 * e),
                      lower=(0, -30 - 14 * wave, 22 * e),
                      hand=(0, -9 * wave, 0),
                      shoulder=(0, 0, -10 * e)))
        # 身体朝观众一侧微微侧倾 + 轻点头
        p["chest"] = (-2.0 * e, 3.0 * e, -1.5 * e)
        p["spine"] = (1.0 * e, 1.5 * e, -1.0 * e)
        p["neck"] = (-3.0 * e, -2.0 * e, 0)
        p["head"] = (-4.0 * e, -3.0 * e, 1.5 * e)
        p["hips"] = (0, 1.5 * e, -1.0 * e)
        return p

    def loc(t):
        u = min(1.0, max(0.0, t / T))
        return (0.02 * window(u, 0.0, 1.0, 0.20), 0.006 * math.sin(math.pi * u), 0.0)

    return f, loc


def pose_liked(T):
    """被夸了：双手抬到身前、身体开心地弹两下、点头。周期 3s。"""
    def f(t):
        u = t / T
        w = 2 * math.pi * u
        bounce = abs(math.sin(w * 2))            # 两次小弹
        nod = math.sin(w * 2 - 0.9)
        p = rest_arms()
        p.update(finger_curl(1.0))
        # 双手在腹前轻握：上臂贴身、前臂向内收，掌心相对。
        # 试过把手举到胸前，但单手只有三个旋转自由度，抬到胸口必然变成「摊手」；
        # 腰腹高度是这组角度唯一能既贴近中线又不穿衣服的位置。
        for side in ("left", "right"):
            p.update(limb(side,
                          upper=(4, -20, -62), lower=(0, -10, -58),
                          hand=(-35, -8, 6), shoulder=(0, 0, -4)))
        # rx 正 = 前倾/低头，所以「前倾致意 + 点头」都是正角（负角是仰头挺胸）
        p["chest"] = (2.6 + 1.2 * bounce, 0, 0)
        p["spine"] = (1.2 + 0.6 * bounce, 0, 0)
        p["neck"] = (2.0 + 2.4 * nod, 0, 0)
        p["head"] = (3.4 + 3.2 * nod, 0, 2.0 * math.sin(w))
        return p

    def loc(t):
        u = t / T
        return (0.0, 0.012 * abs(math.sin(2 * math.pi * u * 2)), 0.0)

    return f, loc


PRESETS = {
    "Waiting": (pose_waiting, 6.0),
    "Appearing": (pose_appearing, 3.2),
    "Liked": (pose_liked, 3.0),
}


# --------------------------------------------------------------------------- 诊断
def diag_motions() -> dict:
    """单骨骼动作，只为验证坐标轴符号（配合 _scratch/_motion_probe.js 看世界坐标）。"""
    def only(bone, ang):
        def f(t):
            return {bone: ang}
        return f

    return {
        "DiagArmZ": (only("leftUpperArm", (0, 0, -70)), 1.0),
        "DiagArmY": (only("leftUpperArm", (0, -70, 0)), 1.0),
        "DiagHeadX": (only("head", (25, 0, 0)), 1.0),
        "DiagRest": (only("head", (0, 0, 0)), 1.0),
    }


def write(name: str, pose_fn, loc_fn, length: float, out: Path, sk: dict) -> Path:
    baked = bake(pose_fn, length, loc_fn)
    data = build_glb(name, baked, sk)
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{name}.vrma"
    p.write_bytes(data)
    moving = sum(1 for b in BONES if not is_still(baked["rot"][b]))
    try:
        shown = p.resolve().relative_to(ROOT)
    except ValueError:
        shown = p
    print(f"  {name:<12} {len(data):>7}B  {length:.1f}s  {int(length * FPS) + 1} 帧  "
          f"动骨 {moving}/{len(BONES)}  -> {shown}")
    return p


def main(argv: list[str]) -> int:
    if "--diag" in argv:
        i = argv.index("--diag")
        out = Path(argv[i + 1]) if len(argv) > i + 1 else Path("/tmp/_diag")
        sk = skeleton()
        print(f"生成诊断动作 -> {out}")
        for n, (f, L) in diag_motions().items():
            write(n, f, None, L, out, sk)
        return 0
    names = [a for a in argv[1:] if not a.startswith("-")] or (
        list(PRESETS) if "--all" in argv else [])
    if not names:
        print(__doc__)
        print("预设：")
        for n, (_, L) in PRESETS.items():
            print(f"  {n:<12} {L:.1f}s")
        return 2
    sk = skeleton()
    print(f"骨架取自 {TEMPLATE.name}：{len(sk['nodes'])} 节点 / {len(sk['humanBones'])} 骨骼")
    for n in names:
        if n not in PRESETS:
            print(f"未知预设 {n}")
            return 2
        f, loc = PRESETS[n][0](PRESETS[n][1])
        write(n, f, loc, PRESETS[n][1], ANIM, sk)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
