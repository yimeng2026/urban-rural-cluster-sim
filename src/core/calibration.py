# -*- coding: utf-8 -*-
"""
数据标定常量（calibration constants）
来源：世界银行公开 API（SP.URB.TOTL.IN.ZS / SP.URB.GROW / NY.GDP.PCAP.KD / SP.POP.TOTL），
     265 国家/地区，1990-2022，约 43,000 观测。拟合与留出检验见仓库根目录
     TRAINING_CALIBRATION_REPORT.md 与 calibration_*.json。
纪律（PFE / garden-sim2real / garden-forecast-null / garden-baserate）：
  - 仅收录"方向稳健且留出可复现"的量；预测层级（level）技能弱，已显式标注。
  - 适用域与反例一并登记，不外推到城邦/微型国家。
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class UrbanRuralCalibration:
    # ---- A. 阶段依赖：城市人口年增速随城市化率线性衰减（N=8389 国家-年）----
    migration_stage_slope: float = -0.0347   # 每 +1pct 城市化率，城市人口年增速下降 0.035pct
    migration_stage_intercept: float = 4.075 # 拟合截距（urban%=0 处外推值，仅作参考）
    mature_urban_pct: float = 88.7           # 外推：城市人口年增速降到 1% 的城市化率（成熟拐点）
    # 经验分桶（2015-2022 均值，pct/yr）：<40→2.81  40-60→2.26  60-75→1.19  >75→0.99
    urban_growth_by_stage = {"<40": 2.81, "40-60": 2.26, "60-75": 1.19, ">75": 0.99}

    # ---- B. 留出预测：damped-trend 衰减系数（5y 视距，留出国家集 201 国）----
    trend_damping: float = 0.90              # 趋势外推须衰减 10%（防过冲）；MAE 0.405 < drift 0.48 < pers 1.02
    heldout_mae = {"damped_trend": 0.405, "drift": 0.48, "persistence": 1.02, "mean": 5.88}
    forecast_skill: bool = True              # damped-trend 通过 forecast-null（打败 drift 与 persistence）

    # ---- C. 收缩基率 ----
    shrink_base_rate_countries_pct: float = 16.5   # 总人口负增长国家占比（2018-2022）
    shrink_urban_base_rate_high_income_pct: float = 30.7  # 高收入组城市人口10y负增长占比
    shrink_urban_base_rate_low_income_pct: float = 9.8

    # ---- 全局 Northam（单曲线拟合偏弱，仅作 regime 分类，不作 level 预测）----
    northam_saturation_L_pct: float = 102.2  # >100% 提示单曲线全局拟合欠定——已登记为弱证据/反例
    northam_r2: float = 0.598
    northam_rmse_pct: float = 14.55

    # ---- 证据指纹（数据文件 sha256，见 calibration_params.json）----
    data_sha256: dict = None  # 运行时由加载器填充

    # 适用域与反例
    applicable_domain = "主权国家/地区宏观城乡结构；排除城邦与城市定义退化区"
    counterexamples = ["LI", "JG", "FO", "AG", "LC"]  # 微型/城邦，urban% 口径退化


CALIB = UrbanRuralCalibration()


def stage_migration_factor(urban_pct: float) -> float:
    """
    返回 0..1 的迁移/虹吸"活跃系数"：城市化越高，rural->urban 净流入越趋于饱和。
    归一化：urban%=成熟拐点(88.7)→~0；urban%≈30→~1。供引擎与 η 使用。
    """
    lo, hi = 30.0, CALIB.mature_urban_pct
    if urban_pct >= hi:
        return 0.0
    if urban_pct <= lo:
        return 1.0
    return (hi - urban_pct) / (hi - lo)


def damped_trend_forecast(last: float, slope: float, horizon: float,
                          damping: float = None) -> float:
    """留出检验支持的衰减趋势外推（替代裸 drift）。"""
    d = CALIB.trend_damping if damping is None else damping
    return last + d * slope * horizon
