# 建筑室内设计 Skill（Residential Interior CAD）

自动化生成符合国标（GB/T）的中文住宅与室内设计二维 CAD 图纸（`.dwg` / `.dxf` / A3 矢量 `.pdf`），支持从需求/平面草图自动生成：
- 原始尺寸图、功能分区图、隔墙定位及墙体做法图
- 多方案平面布置图（含面积标注与中文化图层）
- 家具尺寸图
- 1:30 室内四面立面图

## 目录结构

- `SKILL.md`：AI Agent 技能指令与绘图规范（图层、字体、比例、AutoCAD 2023 `accoreconsole.exe` 无头出图流程）
- `scripts/cad_kit.py`：基于 `ezdxf` 与 `accoreconsole.exe` 的 CAD 图元与出图工具库

## 使用方法

将本文件夹放入任意项目的 `.agents/skills/autocad-interior-cad/` 目录，或全局技能目录 `~/.agents/skills/autocad-interior-cad/` 即可被 AI Agent 自动识别调用。
