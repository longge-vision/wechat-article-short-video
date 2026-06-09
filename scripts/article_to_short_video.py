#!/usr/bin/env python
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


BAD_TERMS = ["白名单", "选题标准", "技术号", "值得单独写", "目标选题"]


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def split_frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---\n"):
        return "", text
    end = text.find("\n---\n", 4)
    if end == -1:
        return "", text
    return text[: end + 5], text[end + 5 :].lstrip()


def heading_title(body: str) -> str:
    match = re.search(r"^#\s+(.+)$", body, flags=re.M)
    return clean(match.group(1)) if match else ""


def field(body: str, name: str) -> str:
    match = re.search(rf"^-\s*{re.escape(name)}[:：]\s*(.+)$", body, flags=re.M)
    return clean(match.group(1)) if match else ""


def section(body: str, name: str) -> str:
    match = re.search(rf"^##\s*{re.escape(name)}\s*\n(?P<content>.*?)(?=^##\s+|\Z)", body, flags=re.M | re.S)
    return match.group("content").strip() if match else ""


def bullets(text: str) -> list[str]:
    items = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            item = re.sub(r"\*\*", "", stripped[2:])
            item = re.sub(r"[:：]\s*", "：", item)
            items.append(clean(item))
    return items


def detect_method(title: str, body: str) -> str:
    text = f"{title} {body[:4000]}".lower()
    for name in ["SuperADD", "CCAD", "CLIP", "DINOv3", "PatchCore", "MoE", "Diffusion"]:
        if name.lower() in text:
            return name
    if "training-free" in text or "免训练" in text:
        return "免训练方案"
    if "zero-shot" in text or "零样本" in text:
        return "零样本方案"
    if "few-shot" in text or "少样本" in text:
        return "少样本方案"
    return "这个新方法"


def detect_angle(title: str, body: str) -> tuple[str, str, str]:
    text = f"{title} {body}".lower()
    method = detect_method(title, body)
    if "superadd" in text or "training-free" in text or "免训练" in body:
        return (
            "不用训练，也能做工业异常分割？",
            f"{method} 的看点，是把强视觉特征、正常样本记忆库和后处理组合起来，做成一条免训练异常分割流程。",
            "它适合先做快速验证：换产品、换光照时，不用立刻重新训练一套模型。",
        )
    if "ccad" in text or "全局特征" in body:
        return (
            "缺陷样本少，模型还总是定位不稳？",
            f"{method} 的思路，是用全局特征约束重建过程，让异常区域更容易从正常外观里显出来。",
            "它的重点不是只判断有没有异常，而是让热力图更适合复核和定位。",
        )
    if "clip" in text or "zero-shot" in text or "零样本" in body:
        return (
            "没有缺陷样本，还能做工业质检吗？",
            f"{method} 尝试借助视觉语言或通用视觉特征，把异常检测从训练样本里解放出来。",
            "这类方法最值得看的是跨类别泛化，而不是单个数据集的平均分。",
        )
    return (
        "工业缺陷检测又有一个新思路。",
        f"{method} 关注的是异常定位、正常模式建模和产线泛化。",
        "真正要看的是它在 MVTec、VisA 这类工业数据集上的稳定性。",
    )


def split_subtitles(narration: str) -> list[str]:
    parts = re.split(r"(?<=[。！？])", narration)
    out: list[str] = []
    for part in parts:
        line = clean(part)
        if not line:
            continue
        while len(line) > 24:
            cut = 24
            for mark in ["，", "、", "；", "："]:
                idx = line.rfind(mark, 0, 24)
                if idx >= 10:
                    cut = idx + 1
                    break
            if len(line) - cut <= 4:
                cut = min(len(line), 30)
            out.append(line[:cut].strip())
            line = line[cut:].strip()
        if line:
            out.append(line)
    return out


def localize_terms(text: str) -> str:
    replacements = {
        "training-free": "免训练",
        "Training-free": "免训练",
        "class-agnostic anomaly segmentation": "类别无关异常分割",
        "Class-agnostic anomaly segmentation": "类别无关异常分割",
        "class-agnostic": "类别无关",
        "anomaly segmentation": "异常分割",
        "memory-bank": "记忆库",
        "memory bank": "记忆库",
        "patch": "图像块",
        "pixel-level": "像素级",
        "image-level": "图像级",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def title_options(method: str, hook: str, paper_title: str) -> list[str]:
    options = [
        hook,
        f"{method} 火在哪里？工业异常检测真正该看这几点",
        "不用堆缺陷样本，工业质检还有这条路线",
        "做 AOI 的注意：异常检测正在从训练模型变成快速验证",
        "一篇论文看懂工业异常分割的新方向",
    ]
    if "SuperADD" in method:
        options[1] = "SuperADD 火在哪里？免训练工业异常分割讲清楚"
        options[2] = "不用训练也能分割缺陷？这条路线适合快速验证"
    if "CCAD" in method:
        options[1] = "CCAD 火在哪里？全局特征如何让缺陷定位更稳"
    return options[:5]


def build_narration(title: str, body: str, duration: int) -> str:
    paper_title = field(body, "标题") or title
    method = detect_method(paper_title, body)
    hook, method_line, value_line = detect_angle(paper_title, body)
    summary_items = bullets(section(body, "实用摘要"))
    method_text = clean(section(body, "方法拆解"))
    experiment_text = clean(section(body, "实验与结果怎么看"))

    key_summary = summary_items[:3]
    if not key_summary:
        key_summary = [
            "它关注缺陷样本少、异常定位难和跨工况泛化不稳这些工业现场问题。",
            "方法核心是用更稳的视觉特征或正常样本建模来找异常区域。",
            "结果需要结合数据集、热力图和失败案例一起看。",
        ]

    method_sentence = method_line
    if method_text:
        method_sentence = clean(method_text.split("。")[0]) + "。"
    experiment_sentence = "实验部分重点看两件事：数据集是否接近真实产线，热力图是否真的落在缺陷区域。"
    if "MVTec" in experiment_text or "VAND" in experiment_text:
        experiment_sentence = "实验里最值得看的，是它在 MVTec、VAND 这类工业数据集和分布偏移场景下是否还稳定。"

    if duration <= 45:
        sentences = [
            hook,
            value_line,
            method_line,
            experiment_sentence,
            "如果你做工业视觉、AOI 或缺陷检测，这类论文值得收藏，不是因为标题新，而是因为它能帮你判断下一步该复现哪条路线。",
            "关注我，后面继续拆工业异常检测和大模型质检论文。",
        ]
    else:
        sentences = [
            hook,
            "很多产线不是没有模型，而是缺陷样本太少，换个产品、换个光照，误报和漏报就一起上来。",
            value_line,
            method_sentence,
            *key_summary,
            experiment_sentence,
            "但注意，公开数据集分数不能直接等于产线效果，真正要复核的是误报、漏报、热力图和部署成本。",
            "如果你做工业视觉、AOI 或缺陷检测，这类方法值得放进方案池里做对比。",
            "关注我，后面继续拆工业异常检测、大模型质检和可落地的论文方法。",
        ]
    return localize_terms("".join(sentences))


def shot_plan(subtitles: list[str], method: str) -> list[str]:
    shots = [
        "0-3s：大字标题压屏，背景用论文图或缺陷热力图，制造停留。",
        "3-10s：口播出镜或产品缺陷图，字幕突出“缺陷样本少、换光照不稳”。",
        f"10-25s：展示论文标题页/方法图，画面标注“{method} 的核心思路”。",
        "25-45s：插入流程图、patch、热力图或表格局部，强调方法不是只做分类，而是定位异常区域。",
        "45-60s：展示数据集名、实验图或可视化对比，字幕提示“不要只看平均分”。",
        "结尾：回到口播或封面图，出现关注引导和下一篇预告。",
    ]
    if len(subtitles) <= 8:
        return shots[:5]
    return shots


def render(article_path: Path, duration: int, platform: str) -> str:
    text = article_path.read_text(encoding="utf-8")
    _, body = split_frontmatter(text)
    title = heading_title(body)
    paper_title = field(body, "标题") or title
    method = detect_method(paper_title, body)
    hook, _, _ = detect_angle(paper_title, body)
    narration = build_narration(title, body, duration)
    subtitles = split_subtitles(narration)
    titles = title_options(method, hook, paper_title)
    cover = titles[0].replace("？", "？\n", 1)
    tags = ["#工业视觉", "#缺陷检测", "#异常检测", "#机器视觉", "#AI论文"]
    if "SuperADD" in method:
        tags.insert(1, "#SuperADD")
    if "CCAD" in method:
        tags.insert(1, "#CCAD")

    bad = [term for term in BAD_TERMS if term in narration]
    if bad:
        raise RuntimeError(f"internal terms leaked into narration: {bad}")

    lines = [
        f"# {method} 短视频口播方案",
        "",
        "## 标题备选",
        "",
        *[f"{idx}. {item}" for idx, item in enumerate(titles, 1)],
        "",
        "## 封面字",
        "",
        cover,
        "",
        "## 口播稿",
        "",
        narration,
        "",
        "## TTS 文本",
        "",
        narration,
        "",
        "## 字幕稿",
        "",
        *[f"{idx:02d}. {line}" for idx, line in enumerate(subtitles, 1)],
        "",
        "## 分镜建议",
        "",
        *[f"- {line}" for line in shot_plan(subtitles, method)],
        "",
        "## 发布文案",
        "",
        f"{hook} 这篇论文的关键不是噱头，而是给工业异常检测提供了一条值得验证的技术路线。做 AOI、机器视觉、缺陷检测的朋友可以收藏。",
        "",
        " ".join(tags),
        "",
        "## 制作参数建议",
        "",
        f"- 平台：{platform}",
        f"- 建议时长：{duration} 秒",
        "- 画幅：9:16",
        "- 字幕：双行以内，大字号，高对比",
        "- 画面：论文图 + 缺陷热力图 + 口播/标题压屏",
        "- 节奏：前 3 秒必须出现痛点和反常识结论",
        "",
    ]
    return "\n".join(lines)


def default_output(input_path: Path) -> Path:
    if input_path.suffix:
        return input_path.with_name(f"{input_path.stem}.short-video{input_path.suffix}")
    return input_path.with_name(f"{input_path.name}.short-video.md")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--platform", choices=["shipinhao", "douyin", "both"], default="both")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output) if args.output else default_output(input_path)
    content = render(input_path, args.duration, args.platform)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    print(str(output_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
