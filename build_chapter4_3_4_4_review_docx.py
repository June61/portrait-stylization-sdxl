# -*- coding: utf-8 -*-
"""生成第四章 4.3 / 4.4 修订稿 Word，供作者确认后再并入 LaTeX / PDF。"""
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "毕业论文配图"
IMG_SUB = IMG / "ch4_multistyle"
OUT = ROOT / "第四章_4.3与4.4_与LaTeX同步稿.docx"

# 正文两张：避开与图 4-1 同人像的 p01，及口罩/无人脸的 p05；选 p02（运动人像）与 p04（另一姿态，Depth 与 §4.3.2 呼应）
MAIN_EXTRA = [
    ("multistyle_canny_p02_messi5.png", "图 4-3  测试人像二（运动姿态肖像）在六种风格参考下的生成结果网格（Canny 条件）"),
    ("multistyle_depth_p04_t1.png", "图 4-4  测试人像四在六种风格参考下的生成结果网格（Depth 条件）"),
]

# 附录 A：六张人像 ×（Canny + Depth）共 12 幅，含与正文图 4-3、图 4-4 相同的两张，便于集中查阅
APPENDIX_FIGS = [
    ("multistyle_canny_p01_lena.png", "附图 A-1  测试人像一，Canny 条件多风格网格"),
    ("multistyle_depth_p01_lena.png", "附图 A-2  测试人像一，Depth 条件多风格网格"),
    ("multistyle_canny_p02_messi5.png", "附图 A-3  测试人像二，Canny 条件多风格网格（与正文图 4-3 相同）"),
    ("multistyle_depth_p02_messi5.png", "附图 A-4  测试人像二，Depth 条件多风格网格"),
    ("multistyle_canny_p03_tom_hanks.png", "附图 A-5  测试人像三，Canny 条件多风格网格"),
    ("multistyle_depth_p03_tom_hanks.png", "附图 A-6  测试人像三，Depth 条件多风格网格"),
    ("multistyle_canny_p04_t1.png", "附图 A-7  测试人像四，Canny 条件多风格网格"),
    ("multistyle_depth_p04_t1.png", "附图 A-8  测试人像四，Depth 条件多风格网格（与正文图 4-4 相同）"),
    ("multistyle_canny_p05_mask_white.png", "附图 A-9  测试样例五（口罩类静物，无可见人脸）多风格生成网格（Canny 条件）"),
    ("multistyle_depth_p05_mask_white.png", "附图 A-10  测试样例五（口罩类静物，无可见人脸）多风格生成网格（Depth 条件）"),
    ("multistyle_canny_p06_mask_blue.png", "附图 A-11  测试人像六（佩戴口罩），Canny 条件多风格网格"),
    ("multistyle_depth_p06_mask_blue.png", "附图 A-12  测试人像六（佩戴口罩），Depth 条件多风格网格"),
]


def add_body(doc, text, first_line_indent_cm=0.74):
    p = doc.add_paragraph(text)
    p.paragraph_format.first_line_indent = Cm(first_line_indent_cm)
    p.paragraph_format.line_spacing = 1.25
    for run in p.runs:
        run.font.name = "宋体"
        run._element.rPr.rFonts.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", "宋体")
        run.font.size = Pt(12)


def add_fig(doc, path: Path, caption_cn, width_cm=14.0):
    if not path.is_file():
        add_body(doc, f"插图文件缺失：{path.name}。")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    cap = doc.add_paragraph(caption_cn)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in cap.runs:
        run.font.name = "宋体"
        run._element.rPr.rFonts.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", "宋体")
        run.font.size = Pt(10.5)
    doc.add_paragraph()


def main():
    doc = Document()

    h = doc.add_heading("第四章节选：4.3 定性结果分析、4.4 消融实验（与 LaTeX 同步稿）", level=0)
    h.runs[0].font.size = Pt(16)

    add_body(
        doc,
        "说明：下文与 portrait_diffusion_thesis_latex/docs/chap04.tex、appendix1.tex 及第四章表 4-1—4-3 一致。图号按本章顺序编排："
        "图 4-1、图 4-2 为总览与条件对比；图 4-3、图 4-4 为正文增补的两张多风格网格；图 4-5 为消融定性拼图（置于 4.4 节）。"
        "附录 A 给出六张测试人像在 Canny 与 Depth 下的全部十二幅多风格网格；其中附图 A-3、A-8 分别与正文图 4-3、图 4-4 为同一输出。",
    )

    doc.add_heading("4.3 定性结果分析", level=1)

    add_body(
        doc,
        "在固定推理步数（30）、guidance_scale=5.0、style_scale=1.0、controlnet_conditioning_scale=0.6、"
        "随机种子 42 的设置下，对 6 张人物照片与 6 张风格参考图在 Canny 与 Depth 两种 ControlNet 条件下各生成 36 张图像，"
        "共 72 组结果。定性展示与表 4-1、表 4-2 的定量统计来自同一批输出，便于图文互证。",
    )

    add_body(
        doc,
        "图 4-1 给出 Canny 结构条件下、以单张人像为代表的多风格拼图：首列为人物原图，其余列为不同风格参考下的生成结果。"
        "从视觉上看，人物轮廓与五官大致位置与 Canny 条件边线一致，说明 ControlNet 在强风格化时仍能起到结构锚定作用。"
        "油画类参考（如《星夜》纹理）在画面上色彩与笔触迁移最为鲜明，与表 4-1 中该类参考的平均 CLIP 风格相似度较高相一致；"
        "建筑/大场景类参考与人物主体在语义上差异较大，生成图虽能吸收色调与氛围，但与参考图的整体相似度在数值上相对偏低，"
        "这与 CLIP 图像嵌入从整体场景统计相似度的机制相符。马赛克、静物纹理等参考则更易在局部笔触或材质上与肖像结合，"
        "在保持姿态的前提下带来明显的块面或肌理变化。",
    )

    add_fig(doc, IMG / "fig_4_1_multistyle_canny.png", "图 4-1  同一人物在多种风格参考下的生成结果（Canny 条件）")

    add_body(
        doc,
        "图 4-2 在相同人物、相同风格参考与相同文本提示下，并列展示 Canny 边缘图、MiDaS 深度图及其对应的生成结果。"
        "Canny 条件对轮廓与发丝等高频边界约束更强，生成结果往往更贴近原图剪影；Depth 条件强调相对深度与体块关系，"
        "对像素级轮廓约束相对宽松，生成图在光影与风格化幅度上通常更自由。与表 4-2 一致：全体样本上 Depth 的平均风格相似度"
        "高于 Canny（约 +0.05），而平均身份保持度低于 Canny（约 −0.06），文本一致性两者接近。实际使用时若更重视“像本人”，"
        "可优先尝试 Canny；若更追求风格张力、可接受面部细节一定漂移，可尝试 Depth。",
    )

    add_fig(doc, IMG / "fig_4_2_canny_vs_depth.png", "图 4-2  同一人物与风格下 Canny 与 Depth 条件生成对比")

    add_body(
        doc,
        "在图 4-1、图 4-2 之外，正文再给出两张按人像展开的多风格网格，用于讨论个体差异。图 4-1 侧重“同一底图、多风格参考”的单页总览；"
        "图 4-2 侧重“同一底图、同一风格参考”下 Canny 与 Depth 条件图及输出的并列对比。补充的两张网格均采用“首列原图、其余六列为六种风格参考对应生成图”的排布，"
        "列顺序与主实验所用风格参考集合一致。",
    )

    add_body(
        doc,
        "图 4-3 为人像二在 Canny 条件下的结果。该人像具有较明显的运动姿态与肢体占比，Canny 条件对肩臂轮廓、衣缘与头部外形提供较强约束；"
        "对比六列输出可见，人物朝向与大致姿态在多风格之间仍相对稳定，说明在非标准正面胸像场景下 ControlNet 仍能起到骨架式对齐作用。"
        "与此同时，油画、马赛克等高纹理参考往往在肤色与衣料块面上引入更强扰动，可与表 4-1 中不同风格参考类目的风格相似度差异相互印证。"
        "该人像在部分 Depth 样本上身份分数偏低，提示结构约束较松时运动姿态与细粒度面部对齐仍可能面临挑战，实际部署时可结合参数或后处理权衡。",
    )

    add_body(
        doc,
        "图 4-4 为人像四在 Depth 条件下的结果，用于与图 4-2 中关于 Depth 的讨论形成呼应。深度图强调体块与前后关系，对发丝、衣缘等高频边界的钉扎弱于 Canny，"
        "生成图在光影层次与笔触铺陈上往往更自由，风格化观感有时更强。可将图 4-4 各列与图 4-2 右半部分在“同一风格参考、不同结构条件”下的差异联系起来理解。"
        "表 4-2 中 Depth 在全体样本上平均风格相似度更高、平均身份保持度更低的趋势，可作为阅读该图时的定量背景。",
    )

    for fname, cap in MAIN_EXTRA:
        add_fig(doc, IMG_SUB / fname, cap)

    add_body(
        doc,
        "其余测试人像的多风格网格与正文图 4-3、图 4-4 所对应的两张，一并收入附录 A，共十二幅附图（附图 A-1—附图 A-12）。",
    )

    doc.add_heading("4.4 消融实验", level=1)

    add_body(
        doc,
        "为分析 InstantStyle 风格解耦、指定层注入与 ControlNet 结构分支各自的贡献，在固定的一张人物照片、一张风格参考与固定文本提示组合上"
        "进行消融实验，各变体输出汇总为表 4-3（数值保留两位小数，与消融实验原始记录一致）。"
        "图 4-5 为同批输出的定性拼图，建议按行或按列与表中各设置一一对照阅读。",
    )

    table = doc.add_table(rows=7, cols=4)
    table.style = "Table Grid"
    hdr = ["设置", "风格相似度", "文本一致性", "身份保持度"]
    for i, t in enumerate(hdr):
        table.rows[0].cells[i].text = t
    rows = [
        ("完整方法（Canny）", "0.68", "0.18", "0.08"),
        ("完整方法（Depth）", "0.66", "0.18", "—"),
        ("去除风格解耦（full IP-Adapter + Canny）", "0.63", "0.20", "0.12"),
        ("风格+布局层注入 + Canny", "0.69", "0.20", "0.09"),
        ("去除 ControlNet（仅 InstantStyle）", "0.66", "0.18", "—"),
        ("仅 ControlNet（无风格图注入）", "0.64", "0.20", "0.16"),
    ]
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            table.rows[r].cells[c].text = val

    doc.add_paragraph()
    cap = doc.add_paragraph("表 4-3  消融实验定量结果")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_body(
        doc,
        "由表 4-3 可见：在保持 Canny 结构分支的前提下，去除 CLIP 解耦而改用标准 IP-Adapter 全层风格注入时，"
        "风格相似度略降，而文本一致性与身份保持度上升，与“参考图内容更易渗入、人脸细节更接近原图”的直观现象相符。"
        "在 InstantStyle 框架内将注入层从“仅风格层”改为“风格+布局层”后，风格相似度与文本一致性均略优于完整 Canny 配置，"
        "可作为需要更强参考布局时的可选模式，但需注意布局层会提高从参考图带入构图信息的风险。",
    )

    add_body(
        doc,
        "去除 ControlNet 后，生成仍可达到较高的风格相似度，但人物姿态与取景不再由条件图严格约束，"
        "定性图中常见身体比例或背景自由度增大的现象；该变体在实测中未得到可靠的人脸身份分数（表中记为“—”）。"
        "“仅 ControlNet、关闭风格图注入”一行在身份保持度上最高，说明结构分支本身有利于保留原图人脸特征，"
        "但整体画面主要依赖文本与深度/边缘条件，艺术风格迁移幅度通常弱于完整管线。完整方法在风格、文本与身份三者之间"
        "提供了可复现的折中；具体偏好仍可通过交互界面中的滑块或命令行调节风格强度、结构条件权重与文本引导强度等参数进一步微调。",
    )

    add_fig(doc, IMG / "fig_4_3_ablation_grid.png", "图 4-5  消融实验定性对比")

    doc.add_heading("附录 A  补充多风格生成结果", level=1)

    add_body(
        doc,
        "本附录列出六张测试人像在 Canny 与 Depth 两种结构条件下的多风格生成网格，共十二幅，与图 4-1、图 4-2 及主实验定量表来自同一批生成与评测。"
        "其中附图 A-3 与正文图 4-3、附图 A-8 与正文图 4-4 为同一图像文件，便于读者在附录中集中浏览全部人像而无需与正文来回检索。",
    )

    for fname, cap in APPENDIX_FIGS:
        add_fig(doc, IMG_SUB / fname, cap, width_cm=13.5)

    doc.save(OUT)
    print("Wrote:", OUT)


if __name__ == "__main__":
    main()
