# hatch-pet — CodeBuddy Skill

生成动画宠物精灵图集（8×9 动画精灵表）的 CodeBuddy Skill。

> 🐣 基于 OpenAI [hatch-pet](https://github.com/openai/skills/tree/main/skills/.curated/hatch-pet) 重新实现，适配 **CodeBuddy** 平台。

## 功能

- 从文本描述、参考图或品牌概念生成完整动画宠物 (8列 × 9行)
- 支持 9 种动画状态: `idle`, `running-right`, `running-left`, `waving`, `jumping`, `failed`, `waiting`, `running`, `review`
- 自动帧提取（基于连接组件/等分插槽/稳定插槽）
- 帧检查和图集验证
- QA 联系人表和动画预览 GIF
- `pet.json` + `spritesheet.webp` 打包
- 定向修复（仅重新生成失败的状态）

## 安装

### 作为 CodeBuddy Skill 安装

将 `hatch-pet/` 目录复制到 CodeBuddy 的 skills 目录：

```bash
# macOS/Linux
cp -r hatch-pet ~/.codebuddy/skills/

# Windows PowerShell
Copy-Item -Recurse hatch-pet "$env:USERPROFILE\.codebuddy\skills\"
```

### 安装依赖

```bash
pip install Pillow
```

## 目录结构

```
hatch-pet/
├── SKILL.md                # CodeBuddy 技能指令文件
├── scripts/
│   ├── prepare_pet_run.py                   # 初始化运行环境
│   ├── extract_strip_frames.py              # 从行条提取帧
│   ├── compose_atlas.py                     # 合成精灵图集
│   ├── validate_atlas.py                    # 验证图集
│   ├── inspect_frames.py                    # 帧检查
│   ├── make_contact_sheet.py                # 生成联系人表
│   ├── render_animation_previews.py         # 渲染动画预览
│   └── derive_running_left_from_running_right.py  # 镜像生成左方向
├── references/
│   └── animation-rows.md                   # 动画行规范
└── assets/
```

## 使用流程

1. **初始化**: `python prepare_pet_run.py --pet-name "MyPet" --output-dir ./my-run`
2. **生成基础宠物**: 使用 CodeBuddy 的 `image_gen` 工具生成基础图
3. **生成动画行**: 按依赖顺序生成 9 个动画状态的行条
4. **提取帧**: `extract_strip_frames.py --decoded-dir ./my-run/decoded --output-dir ./my-run/frames`
5. **检查帧**: `inspect_frames.py --frames-root ./my-run/frames --json-out ./my-run/qa/review.json`
6. **合成图集**: `compose_atlas.py --frames-root ./my-run/frames --output ./my-run/final/spritesheet.png --webp-output ./my-run/final/spritesheet.webp`
7. **验证图集**: `validate_atlas.py ./my-run/final/spritesheet.webp --json-out ./my-run/final/validation.json`
8. **QA**: `make_contact_sheet.py` + `render_animation_previews.py`
9. **打包**: 创建 `pet.json` + `spritesheet.webp`

## 许可

本项目根据 MIT 许可授权。详见 [LICENSE](LICENSE) 文件。

## 致谢

基于 OpenAI 的 [hatch-pet](https://github.com/openai/skills/tree/main/skills/.curated/hatch-pet) 技能重新实现，感谢 OpenAI 开源社区。
