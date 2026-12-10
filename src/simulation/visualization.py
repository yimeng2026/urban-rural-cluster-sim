"""
仿真结果可视化模块：自动配置中文字体并生成4组高清对比图 (PNG)
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pandas as pd


def _configure_cjk_font() -> None:
    candidates = ["Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Micro Hei", "SimHei", "DejaVu Sans"]
    available = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in available:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            break
    plt.rcParams["axes.unicode_minus"] = False


def generate_all_charts(
    out_dir: Path,
    t9_ok: pd.DataFrame,
    t9_bad: pd.DataFrame,
    t2_cont: pd.DataFrame,
    t2_break: pd.DataFrame,
    t1_trap: pd.DataFrame,
    t1_fix: pd.DataFrame,
) -> None:
    _configure_cjk_font()
    out_dir.mkdir(parents=True, exist_ok=True)

    # 图1：T9 收缩型精简体 60个月对比（中心镇租金/腹地财政/净流向η）
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), dpi=150)
    axes[0].plot(t9_ok["month"], t9_ok["town_rent"], label="规范四闸门(含租金闸门)", color="#1b7837", linewidth=2.2)
    axes[0].plot(t9_bad["month"], t9_bad["town_rent"], label="无租金闸门(挤出原住民)", color="#c51b7d", linestyle="--", linewidth=2.2)
    axes[0].set_title("T9 中心镇租金指数演进")
    axes[0].set_xlabel("月份")
    axes[0].set_ylabel("租金指数(基准=100)")
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.25)

    axes[1].plot(t9_ok["month"], t9_ok["village_fiscal"], label="规范执行(M49绩效拨款转向)", color="#1b7837", linewidth=2.2)
    axes[1].plot(t9_bad["month"], t9_bad["village_fiscal"], label="未改按人头拨款(双倍失血)", color="#c51b7d", linestyle="--", linewidth=2.2)
    axes[1].axvline(49, color="#666666", linestyle=":", linewidth=1.2)
    axes[1].set_title("T9 腹地财政结余对比")
    axes[1].set_xlabel("月份")
    axes[1].set_ylabel("财政结余(万元)")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.25)

    axes[2].plot(t9_ok["month"], t9_ok["eta"], label="规范执行 η", color="#1b7837", linewidth=2.2)
    axes[2].plot(t9_bad["month"], t9_bad["eta"], label="违背规则 η", color="#c51b7d", linestyle="--", linewidth=2.2)
    axes[2].axhline(1.2, color="#2166ac", linestyle=":", label="健康线 η=1.2")
    axes[2].axhline(0.8, color="#b2182b", linestyle=":", label="抽水机警戒线 η=0.8")
    axes[2].set_title("T9 净流向系数 η = O/S")
    axes[2].set_xlabel("月份")
    axes[2].set_ylabel("η")
    axes[2].legend(fontsize=8)
    axes[2].grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(out_dir / "exp1_t9_5year_comparison.png")
    plt.close(fig)

    # 图2：T2 都市圈梯度体 中间镇稳态 vs 梯度断裂
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=150)
    axes[0].plot(t2_cont["month"], t2_cont["mid_pop"], label="中间镇稳定(T=6m, H=60m)", color="#2166ac", linewidth=2.2)
    axes[0].plot(t2_break["month"], t2_break["mid_pop"], label="中间镇断裂(T=36m, H=12m)", color="#d6604d", linestyle="--", linewidth=2.2)
    axes[0].axvline(15, color="#666666", linestyle=":", label="M15冲击节点")
    axes[0].set_title("T2 中间镇人口承载对比")
    axes[0].set_xlabel("月份")
    axes[0].set_ylabel("中间镇人口")
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.25)

    axes[1].plot(t2_cont["month"], t2_cont["edge_young"] * 100, label="梯度连续(边缘青壮年占比%)", color="#2166ac", linewidth=2.2)
    axes[1].plot(t2_break["month"], t2_break["edge_young"] * 100, label="梯度断裂(边缘快速空心化)", color="#d6604d", linestyle="--", linewidth=2.2)
    axes[1].set_title("T2 边缘县 20-39岁人口占比")
    axes[1].set_xlabel("月份")
    axes[1].set_ylabel("占比 (%)")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(out_dir / "exp2_t2_gradient_comparison.png")
    plt.close(fig)

    # 图3：T1/T7 流域生态补偿 H<T 陷阱 vs 延H法定修复
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=150)
    axes[0].plot(t1_fix["month"], t1_fix["up_eco"], label="延H缩T法定修复(H=120m,T=6m)", color="#006837", linewidth=2.2)
    axes[0].plot(t1_trap["month"], t1_trap["up_eco"], label="H<T陷阱(H=12m<T=36m)", color="#a50026", linestyle="--", linewidth=2.2)
    axes[0].set_title("T1/T7 上游生态资产演进")
    axes[0].set_xlabel("月份")
    axes[0].set_ylabel("生态资产指数")
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.25)

    axes[1].plot(t1_fix["month"], t1_fix["eta"], label="法定修复 η", color="#006837", linewidth=2.2)
    axes[1].plot(t1_trap["month"], t1_trap["eta"], label="H<T陷阱 η", color="#a50026", linestyle="--", linewidth=2.2)
    axes[1].axhline(1.2, color="#2166ac", linestyle=":")
    axes[1].axhline(0.8, color="#b2182b", linestyle=":")
    axes[1].set_title("T1/T7 流域净流向系数 η")
    axes[1].set_xlabel("月份")
    axes[1].set_ylabel("η")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(out_dir / "exp3_t1_watershed_ht_trap.png")
    plt.close(fig)
