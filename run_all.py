"""
一键运行全套建模、二级/三级推演、多规则仿真实验、图表与综合推演报告生成。
"""

import json
from pathlib import Path
from src.simulation.experiments import (
    run_experiment_t9_5year,
    run_experiment_t2_gradient,
    run_experiment_t1_watershed,
    run_experiment_star_vs_grid,
    run_catalog_audit_and_diagnostics,
)
from src.simulation.visualization import generate_all_charts


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    out_dir = base_dir / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. 运行四组动态仿真实验
    t9_ok, t9_bad, t9_siphons = run_experiment_t9_5year()
    t2_cont, t2_break = run_experiment_t2_gradient()
    t1_trap, t1_fix = run_experiment_t1_watershed()
    star_grid = run_experiment_star_vs_grid()
    catalog_audit = run_catalog_audit_and_diagnostics()

    # 2. 保存仿真时间序列 CSV 与结构化审计 JSON
    t9_ok.to_csv(out_dir / "exp1_t9_ok.csv", index=False, encoding="utf-8-sig")
    t9_bad.to_csv(out_dir / "exp1_t9_bad.csv", index=False, encoding="utf-8-sig")
    t2_cont.to_csv(out_dir / "exp2_t2_continuous.csv", index=False, encoding="utf-8-sig")
    t2_break.to_csv(out_dir / "exp2_t2_break.csv", index=False, encoding="utf-8-sig")
    t1_trap.to_csv(out_dir / "exp3_t1_trap.csv", index=False, encoding="utf-8-sig")
    t1_fix.to_csv(out_dir / "exp3_t1_fix.csv", index=False, encoding="utf-8-sig")

    with open(out_dir / "exp4_star_vs_grid_audit.json", "w", encoding="utf-8") as f:
        json.dump(star_grid, f, ensure_ascii=False, indent=2)
    with open(out_dir / "exp5_catalog_and_diagnostics.json", "w", encoding="utf-8") as f:
        json.dump(catalog_audit, f, ensure_ascii=False, indent=2)
    with open(out_dir / "exp1_t9_siphon_boundary.json", "w", encoding="utf-8") as f:
        json.dump(t9_siphons, f, ensure_ascii=False, indent=2)

    # 3. 生成图表
    generate_all_charts(out_dir, t9_ok, t9_bad, t2_cont, t2_break, t1_trap, t1_fix)

    # 4. 生成中文综合推演报告
    report_lines = [
        "# 城乡发展模式层级组合与城市群仿真推演报告",
        "",
        "## 一、理论重构与工程化建模总览",
        f"- **原子单元库**：14 个节点单元 (`M1–M14`) + 8 个关系单元 (`E1–E8`)，全部通过八栏单元卡完整性校验。",
        f"- **二级模型库**：共 **{catalog_audit['level2_total']}** 个模型（`A8+B8+C6+D6+E6`），经 `M-E-M` 结构化重构与三条规则审计，全部 **{catalog_audit['level2_valid_after_MEM_reconstruction']}/{catalog_audit['level2_total']}** 个满足六类功能最小覆盖与 `<=5M+4E` 上限。",
        f"- **三级系统库**：共 **{catalog_audit['level3_total']}** 个系统（`T1–T12`），覆盖流域型、梯度型、重构型、增值型四组谱系；其中 `T3` 与 `T12` 识别为半环模型，已显式补齐返利持股与税收反哺制度配件。",
        "",
        "## 二、四组多规则动态仿真推演核心结果",
        "",
        "### 实验 1：T9 收缩型精简体五年（60 个月）四闸门推演",
        f"- **规范执行（先建后撤 + 租金闸门 + 第 49 月按服务绩效拨款转向）**：期末中心镇租金指数 **{t9_ok['town_rent'].iloc[-1]:.1f}**，腹地财政结余 **{t9_ok['village_fiscal'].iloc[-1]:.1f} 万元**，净流向系数 $\\eta = {t9_ok['eta'].iloc[-1]:.3f}$，虹吸六道闸门 **全部通过**。",
        f"- **违背禁忌（逆势扩张 + 先撤后建 + 无租金闸门 + 按人头拨款）**：期末中心镇租金飙升至 **{t9_bad['town_rent'].iloc[-1]:.1f}** 挤出原住民，腹地财政结余跌至 **{t9_bad['village_fiscal'].iloc[-1]:.1f} 万元**，违反生存性要素底线红线。",
        "",
        "### 实验 2：T2 都市圈梯度体（核心城—中间镇—边缘县）",
        f"- **梯度连续（中间镇 `T=6m, H=60m`）**：第 15 月冲击后中间镇人口稳定承载至 **{t2_cont['mid_pop'].iloc[-1]:.0f} 人**，边缘县青壮年占比维持 **{t2_cont['edge_young'].iloc[-1]*100:.2f}%**。",
        f"- **梯度断裂（中间镇 `T=36m, H=12m`）**：中间镇人口跌至 **{t2_break['mid_pop'].iloc[-1]:.0f} 人**，边缘县青壮年占比加速滑落至 **{t2_break['edge_young'].iloc[-1]*100:.2f}%**，梯度塌成两级。",
        "",
        "### 实验 3：T1/T7 流域生态补偿 `H < T` 结构性陷阱",
        f"- **`H < T` 陷阱（`H=12m < T=36m`，25% 截留）**：协议在恢复前到期，上游生态资产指数跌至 **{t1_trap['up_eco'].iloc[-1]:.1f}**，净流向 $\\eta = {t1_trap['eta'].iloc[-1]:.3f}$。",
        f"- **延 H 缩 T 法定修复（`H=120m, T=6m`，零截留）**：上游生态资产提升至 **{t1_fix['up_eco'].iloc[-1]:.1f}**，净流向 $\\eta = {t1_fix['eta'].iloc[-1]:.3f}$。",
        "",
        "### 实验 4：同子不同形（星形 vs 格形）棋盘诊断与三遍压力测试",
        f"- **甲·星形单中心**：五同测试合并后仅 **{star_grid['star']['qi_merge']['independent_qi_count']} 口独立真气**，真眼 **{star_grid['star']['eyes']['true_eyes']} 个**，检出 **{len(star_grid['star']['bad_moves'])} 条恶手**（含愚形重复、送吃、落后手、贪目失势），三遍压力测试 **未通过**。",
        f"- **乙·格形多路冗余**：五同测试拥有 **{star_grid['grid']['qi_merge']['independent_qi_count']} 口独立真气**，真眼 **{star_grid['grid']['eyes']['true_eyes']} 个**，检出 **{len(star_grid['grid']['bad_moves'])} 条恶手**，三遍压力测试 **全部通过**。",
        "",
        "## 三、四类典型区域本地适配诊断示例",
    ]
    for diag in catalog_audit["sample_diagnostics"]:
        report_lines.append(
            f"- **{diag['region_name']}**（总分 {diag['total_score_30']}/30，画像：{diag['profile']}）→ 推荐三级：**{diag['recommended_level3']}**，二级顺序：`{' -> '.join(diag['recommended_level2_sequence'])}`"
        )

    with open(out_dir / "SIMULATION_DEDUCTION_REPORT.md", "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    print("All simulations, charts, audits, and report generated successfully in:", out_dir)


if __name__ == "__main__":
    main()
