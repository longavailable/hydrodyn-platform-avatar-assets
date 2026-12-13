#!/usr/bin/env python3
"""把 VRoid Hub 上**已审查通过**的形象收进本仓（白名单制）。

为什么要白名单而不是「扫目录就往里收」
--------------------------------------
平台的铁律是「不得含国旗、民族服饰、政治相关、反华元素、侵权」，而 VRoid Hub 上
绝大多数模型的企业商用/再分发是**默认禁止**的。人手拖一个 .vrm 进目录就入库，
迟早会把一个 commercialUsage=personalNonProfit 的模型发到客户机器上。所以：

- 许可与内容审查结论固化在 `HUB_CATALOG`（准入）/ `HUB_BLOCKED`（已判定排除）里，
  依据见同级 `CANDIDATES.md`；
- 本脚本只做「认领 + 复核 + 落位」，**不认识的模型一律拒收**；
- 认领靠**文件字节数**：VRoid Hub API 给的 `original_file_size` 与下载件逐字节
  相等，比文件名可靠（浏览器下载的文件名不可控）。

用法：
    python tools/import_vroidhub.py <下载目录>            # 只看会做什么
    python tools/import_vroidhub.py <下载目录> --apply    # 真落位到 models/

入库后还要两步人工动作（脚本会提醒）：生成同名缩略图、在
`backend/app/ai_avatars.py` 加中文名。
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_meta import gltf_json, meta_of, sha256        # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"

#: 准入白名单。`bytes` 是上游 original_file_size，用于认领下载件；
#: 许可字段抄自 VRoid Hub 公开 API（vrm_meta / license），判据见 CANDIDATES.md。
HUB_CATALOG: dict[str, dict] = {
    "8774436066580901785": {
        "id": "Madame_TIFF", "name": "Madame TIFF", "author": "TronSpectra",
        "bytes": 17298964, "spec": "1.0", "credit": "unnecessary",
        "commercial": "corporation", "redistribution": True, "modification": "allow",
    },
    "2531412225150499661": {
        "id": "Elaina_updated", "name": "Elaina (updated)", "author": "TronSpectra",
        "bytes": 15571236, "spec": "1.0", "credit": "unnecessary",
        "commercial": "corporation", "redistribution": True, "modification": "allow",
    },
    "3307220714987258961": {
        "id": "Vivienne_updated", "name": "Vivienne (updated)", "author": "TronSpectra",
        "bytes": 14341124, "spec": "1.0", "credit": "unnecessary",
        "commercial": "corporation", "redistribution": True, "modification": "allow",
    },
    "1138419503035836298": {
        "id": "model_14", "name": "model 14", "author": "4tlaz",
        "bytes": 17393636, "spec": "0.x", "credit": "necessary",
        "commercial": "allow", "redistribution": True, "modification": "allow",
    },
    "3783809113725899637": {
        "id": "Saheka", "name": "Saheka", "author": "digital_K",
        "bytes": 16108548, "spec": "1.0", "credit": "unnecessary",
        "commercial": "corporation", "redistribution": True, "modification": "allow",
    },
    "5157455631028632402": {
        "id": "Savi_combat_uniform", "name": "Savi combat uniform", "author": "白い白米",
        "bytes": 20558044, "spec": "0.x", "credit": "unnecessary",
        "commercial": "allow", "redistribution": True, "modification": "allow",
    },
}

#: 已判定排除，收到就报错（别等它悄悄混进来）。
HUB_BLOCKED: dict[str, str] = {
    "3517193298699033227": "作者简介「無断転載、無許諾生成AI利用は禁止」——禁止未授权生成式 AI 使用",
    "1237674191566617492": "同上（同一作者），且原作标 ショタ 少年向",
    "482194375609869633": "许可 redistribution=disallow，禁止再分发",
    "6177574947386091327": "许可 redistribution=disallow，禁止再分发",
    "4160517236097606284": "许可 redistribution=disallow 且 modification=disallow",
}

BY_BYTES = {v["bytes"]: (mid, v) for mid, v in HUB_CATALOG.items()}


def file_license(path: Path) -> tuple[str, dict]:
    """读文件内声明，独立复核一次（不轻信 API，也不轻信文件名）。"""
    g = gltf_json(path)
    spec, meta = meta_of(g)
    return spec, meta


def check_license(spec: str, meta: dict) -> tuple[bool, str]:
    """按文件内 meta 复判「可随产品分发」。返回 (通过, 理由)。"""
    if spec == "VRM 1.0":
        comm = meta.get("commercialUsage")
        redis = meta.get("allowRedistribution")
        mod = str(meta.get("modification") or "")
        ok = comm in ("corporation", "personalProfit") and redis is True and mod.startswith("allow")
        return ok, f"1.0 commercialUsage={comm} redistribution={redis} modification={mod}"
    # VRM 0.x：VRoid Hub 把那套参数塞在 otherPermissionUrl 的 query 里
    url = meta.get("otherPermissionUrl") or meta.get("otherLicenseUrl") or ""
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    comm = q.get("corporate_commercial_use")
    redis = q.get("redistribution")
    mod = q.get("modification")
    lic = meta.get("licenseName")
    ok = comm == "allow" and redis == "allow" and mod == "allow" and lic in ("Other", "CC0", "CC_BY")
    return ok, f"0.x licenseName={lic} corporate={comm} redistribution={redis} modification={mod}"


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    src = Path(argv[1])
    apply = "--apply" in argv
    if not src.is_dir():
        print(f"目录不存在: {src}")
        return 2
    files = sorted(p for p in src.iterdir() if p.suffix.lower() == ".vrm")
    print(f"扫描 {src} — {len(files)} 个 .vrm")
    plan: list[tuple[Path, dict]] = []
    bad = 0
    for p in files:
        size = p.stat().st_size
        hit = BY_BYTES.get(size)
        if hit is None:
            spec, meta = file_license(p)
            title = meta.get("name") or meta.get("title") or "?"
            hint = "（不在白名单，可能是已排除项或非本次候选）"
            for mid, why in HUB_BLOCKED.items():
                if why and title and title.lower() in why.lower():
                    hint = f"已排除：{why}"
            print(f"  [拒收] {p.name:<40} {size:>10}B  title={title!r} {hint}")
            bad += 1
            continue
        mid, rec = hit
        spec, meta = file_license(p)
        ok, why = check_license(spec, meta)
        tag = "OK  " if ok else "许可不过"
        print(f"  [{tag}] {p.name:<40} {size:>10}B -> {rec['id']}.vrm   ({why})")
        if not ok:
            bad += 1
            continue
        plan.append((p, rec))

    print(f"\n可入库 {len(plan)} 个，拒收 {bad} 个")
    if not apply:
        print("（未加 --apply，未做任何改动）")
        return 0 if bad == 0 else 1

    MODELS.mkdir(exist_ok=True)
    out = []
    for p, rec in plan:
        dst = MODELS / f"{rec['id']}.vrm"
        shutil.copy2(p, dst)
        out.append({"path": f"models/{dst.name}", "bytes": dst.stat().st_size,
                    "sha256": sha256(dst), "author": rec["author"],
                    "upstream": f"https://hub.vroid.com/characters?model={[k for k, v in HUB_CATALOG.items() if v is rec][0]}",
                    "credit": rec["credit"]})
        print(f"  -> {dst.relative_to(ROOT)}  ({dst.stat().st_size} B)")
    json.dump(out, open(ROOT / "_import_log.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\n下一步（人工）：")
    print("  1. 生成同名缩略图：node _scratch/_thumbs.js " + " ".join(r["id"] for _, r in plan))
    print("  2. backend/app/ai_avatars.py 里加中文名与推荐语（id 见上）")
    print("  3. python tools/probe_meta.py --json > MANIFEST.json && 重跑数字人回归")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
