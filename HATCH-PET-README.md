# 项目说明

本文档是根据 OpenAI 官方 hatch-pet Skill (https://github.com/openai/skills/tree/main/skills/.curated/hatch-pet)
重新实现的 CodeBuddy 兼容版本。

## 适配说明

### 原始版本依赖

原始 OpenAI 版本的 hatch-pet Skill 依赖 Open AI 平台的专有能力：
- `$imagegen` 系统技能（图像生成）
- `$CODEX_HOME` 环境变量
- OpenAI Codex 的父子代理编排模式

### 适配到 CodeBuddy

本版本对原始代码进行了以下适配：

1. **图像生成** — 将 `$imagegen` 调用替换为 CodeBuddy 的 `image_gen` 工具
2. **文件路径** — 移除 `$CODEX_HOME` 依赖，使用标准工作目录路径
3. **Skill 结构** — 按照 CodeBuddy Skill 规范重新组织（SKILL.md + scripts/references/assets）
4. **编排逻辑** — SKILL.md 中提供完整的 Step-by-Step 工作流程指令
5. **Windows 兼容** — 脚本适配 Windows PowerShell 命令语法

### 未修改的部分

- 所有 Python 图像处理脚本保持原始算法逻辑不变
- 帧提取、图集合成、验证等确定性管线保持不变
- 提示词模板和动画状态定义保持不变

## 文件清单

```
hatch-pet-skill/
├── README.md
├── requirements.txt
└── hatch-pet/
    ├── SKILL.md
    ├── scripts/
    │   ├── prepare_pet_run.py
    │   ├── extract_strip_frames.py
    │   ├── compose_atlas.py
    │   ├── validate_atlas.py
    │   ├── inspect_frames.py
    │   ├── make_contact_sheet.py
    │   ├── render_animation_previews.py
    │   └── derive_running_left_from_running_right.py
    ├── references/
    │   └── animation-rows.md
    └── assets/
```
