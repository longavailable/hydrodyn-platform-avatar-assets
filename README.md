# avatar-assets — 数字人形象与动作

平台 AI 数字人用的 3D 素材。**只有二进制资产，没有代码。**

```
avatar-assets/
├── models/     7 款 VRM 形象（VRoid，CC0）
├── anim/       11 个 VRMA 动作
├── thumbs/     7 张 400×400 预览图（我们渲染的）
├── unused/     2 个未接入的旧文件（留档，勿分发）
├── MANIFEST.json   事实快照：文件 / 字节数 / sha256 / 文件内许可声明
├── ASSETS.md       🔴 先读这个：逐项来源、许可、哪些是我们自己的
└── tools/probe_meta.py   重新计算清单里的事实
```

## 它怎么被用起来

`hydrodyn-platform` 把它当**子模块**（不是 vendored 复制），镜像构建时拷进
前端的静态目录：

```dockerfile
# hydrodyn-platform/backend/Dockerfile
COPY frontend ./frontend
COPY avatar-assets ./frontend/assets/avatar      # 浏览器侧路径仍是 /assets/avatar/…
```

所以页面里的 URL（`/assets/avatar/models/character.vrm`）与本仓的目录结构
一一对应，改目录结构等于改前端，别随意动。

本地开发：

```bash
git clone --recurse-submodules https://github.com/longavailable/hydrodyn-platform.git
# 或者已经克隆过、仓里看到的是空目录时：
git submodule update --init --recursive
```

`frontend` 仓的 `.gitignore` 里排除了 `assets/avatar/` ——
资产只在本仓有一份，前端仓不重复存。

## 许可

形象与动作是第三方资产，**许可以 `ASSETS.md` 与 `MANIFEST.json` 为准，
不适用本仓代码侧的 MIT/商业条款**。

- 7 款 VRM：文件内声明 CC0 / Everyone / 商用 Allow → 可随产品分发。
- 11 个 VRMA：**文件内无许可声明**（VRMA 规范不带 license 字段），
  对外公开发布前必须补上游来源。详见 `ASSETS.md` 结尾的风险说明。
- `unused/`：许可不明或非 CC0，**不得随产品分发**。
