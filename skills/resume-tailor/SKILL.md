---
name: resume-tailor
description: Tailor a designed .docx resume to one job description without moving the layout — inspect the template's line budgets, write the edit spec, apply it with resumeforge edit --check, and report the JD coverage. Use when the user pastes a JD and asks for a tailored resume version, or for wording changes to an existing resume.
---

# Resume tailoring (JD → layout-safe edit)

The engine (`resumeforge`) guarantees the layout; this skill supplies the
judgement: what to change, what to cut, and what to say instead.

## 前置

```bash
pip install -e .        # 在仓库根目录装一次；没装就用 python -m resumeforge 代替 resumeforge
```

命令都在**仓库根目录**执行；`<简历.docx>` 用绝对路径或相对仓库的路径。

## When to use

- 用户贴了一个 JD，要求「按这个改一版简历」
- 用户要求改某一段文字、调间距，但不能动版式
- 需要在多份岗位版本之间保持同一套版式

Not for: 从零做一份新简历（那是排版问题，不是改写问题）。

## Three steps

### 1. 先量模板，不要凭感觉写

```bash
resumeforge inspect "<简历.docx>" -o profile.json
```

profile 里每个文本框给出 `lines_fit`（这个框能装几行）和 `capacity_cjk`
（一行约几个汉字）。**改写前先对预算**，否则改完才发现放不下。

经验法则：一行 ≈ 46 个汉字（11pt / 521.9pt 宽 / 7.2pt 内边距）。
一个 71.4pt 的框 = 3 行；90.4pt = 4 行；242.4pt = 12 行。

### 2. 写 edits.json

```json
{"boxes": [{"match": "<框里现有的一段文字>", "set": {"<段落序号>": "<新文字>"}}]}
```

- `match` 用框里**现有的**文字片段，别用想改成的文字
- `set` 的键是段落序号（0 起），空段落也在内
- 只想挪位置用 `moves`（`dy` 单位 pt，负数是往上）

**保持行数不变是硬约束**：改写后的段落行数必须与原来相同，否则框会撑破。
需要加内容时，先确认目标框有 `lines_fit` 余量。

### 3. 改 + 校验

```bash
resumeforge edit "<简历.docx>" --edits edits.json -o "<新文件>.docx" --check
```

`--check` 会跑四条规则：形状是否在 run 内、Choice/Fallback 是否一致、
文字是否超出框、样式是否被压平（两色行变单色）。**出现 problem 就不要交付**。

## 四条硬规则（都是踩过的坑）

1. **形状必须在 `<w:r>` 里**——直接挂在 `<w:p>` 上，Word 会静默丢弃整个形状，
   表现为「这一节整块消失」。
2. **改文字必须同步 VML 兼容层**——只改 DrawingML 分支，WPS 里会显示旧内容。
3. **行数不能超**——文本框高度固定，超出的行会压到下一节。
4. **两色行不能压平**——「蓝字职务 + 黑字描述」这种一行两段的写法，用
   `set_text` 整行替换会把整行刷成第一段的颜色；修复走 `resumeforge` 的
   双 run 重建，而不是重新输入一遍。

## 改写时的取舍

- **删**：与这个 JD 无关的技能、竞赛、经历（每个版本只留能对上职责的证据）
- **换词**：优先抄 JD 的原词（"数据清洗""校对与格式核查""候选人体验"）
- **排序**：把最贴 JD 的那段经历/那行技能提到第一行
- **不编**：没有的经历不写；能迁移的写成迁移关系（如"审计底稿的校对与格式规范"→"文件中英校对"）

## 交付前

- `verify` 返回 0 problem
- 逐条对比 JD 职责，说清哪条命中了、哪条是缺口
- 用户需要确认的事实项（可实习时长、某段经历是否属实）单独列出来

