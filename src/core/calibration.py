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


# ---- ① 中国本国标定（真实数据：Kaggle "China's Population by urban/rural and gender" 1949-2021，
#      世界银行中国序列；见 outputs/china_calibration.json，含数据 sha256）----
CHINA = {
    "urban_pct": {1990: 26.4, 2010: 49.9, 2021: 64.7},
    "rural_pop_change_pct_per_yr": -2.67,   # 2011-2021 乡村人口年均
    "urban_pop_change_pct_per_yr": 2.87,    # 2011-2021 城镇人口年均
    "forecast_heldout_8y_mae": {"damped_trend": 0.23, "drift": 0.62, "logistic": 2.71, "persistence": 6.13},
    "stage_now": "mid-gradient（城市化≈65%，尚未饱和：rural->urban 仍在高强度迁移；结构 logistic 因未饱和 L 不可辨识，近期用 damped-trend）",
    # 收缩基率（公开研究，非本地计数）：龙瀛团队 2010-2020 识别 266 个收缩地级城市、1507/2896≈52% 区县收缩
    "shrink_base_rate": {"shrink_cities_2010_2020": 266, "shrink_district_share_pct": 52.0,
                         "source": "龙瀛团队, 2010-2020 中国城市收缩识别；国家发改委收缩城市四类诱因"},
}

# ---- ① 地级市反演（leiii/census, MIT；emcee 后验，95% CrI）见 outputs/bayes_posteriors.json ----
#  真实可证：老龄化增量是收缩最强驱动；裸"到更强城市距离"在城市聚合口径不成立。
CHINA_INVERSION = {
    "city_panel": {"N_cities": 358, "shrink_base_rate_pct": 43.6, "source": "leiii/census MIT (七普/六普)"},
    "shrink_classifier_holdout": {"auc": 0.872, "acc": 0.796, "base_rate_acc": 0.564, "beats_null": True},
    "growth_posterior_std_coef": {   # emcee 后验(标准化)，95% CrI
        "z_urban2010": [7.358, 6.449, 8.288],     # 2010 城市化越高→人口增长越高( urban 拉力)
        "z_aging_delta": [-10.909, -11.827, -9.990],  # 老龄化增量→人口增长显著下降(收缩主因)
    },
    "price_vs_fundamentals_std_coef": {  # 近12月新盘YoY房价；窗2021-26 vs 普查2010-20=水平相关非因果
        "z_logpop":    [-0.090, -0.621, 0.445],   # 跨0：人口规模不预测近期房价
        "z_urban":     [0.369, -0.364, 1.105],
        "z_popgrowth": [-0.599, -1.168, -0.021],  # 负：先期高增长(过剩)城市房价跌更多
        "z_tier":      [-0.805, -1.599, -0.002],  # 负：低线(小)城市房价跌幅更大
    },
    "distance_siphon_proxy": {"R2": 0.003, "verdict": "未通过", "note": "裸距离×势差在城市聚合口径不成立"},
}

# ---- ④ 跨省流域横向生态补偿（公开协议条款；见 outputs/eco_comp.json, scripts/eco_comp.py）----
#   经验标定：多数首轮协议年限 H≈3年，而跨界水质/面源修复期 T≈3-10年 → 普遍 H≤T（模型'将断'陷阱）
ECO_COMP = {
    "n_basins": 5, "median_first_round_years": 3, "share_first_round_le_3yr_pct": 80.0,
    "share_with_auto_settle_pct": 20.0,
    "calibrated_rule": "协议每轮年限 H 应 ≥ 修复期 T；经验落地：≥5年，或'3年+自动续期'条款（新安江2023轮已延到5年并加'基数+GDP增速'自动结算）。",
    "evidence_link": "支持 level3_systems H<T 闸门 与 qi_ledger 护气优先级 延H>缩T>换根>加钱。",
    "basins": ["新安江", "东江", "九洲江", "赤水河", "潮白河/密云"],
}

# ---- ② 县级三/四点普查面板（《六期人口普查区县级数据》xlsx + leiii/census 2020；n=2388 县）----
#   来源含插值早期点(1990/2000)，2010/2020 为普查实数；2010 一致性中位比 1.000/corr 0.866。见 outputs/county_panel.json
CHINA_COUNTY = {
    "n_counties": 2388,
    "shrink_base_rate_by_decade_pct": {"2000_2010": 41.2, "2010_2020": 57.3},  # 收缩在加速
    "median_growth_pct_by_decade": {"2000_2010": 2.76, "2010_2020": -2.54},     # 增速由正转负
    "deceleration_pct": -5.30,                                                   # 两点→三点实测的阶段减速
    "growth_persistence_corr_0010_vs_1020": 0.141,                              # 跨十年增长几乎不具延续性
    "classifier_auc_aging_only": 0.836,
    "classifier_auc_aging_plus_prior_growth": 0.838,                            # 加历史增长几乎无提升
    "takeaway": "收缩加速与阶段减速被三/四点实测确认；但'过去增长'不预示'未来收缩'，主驱动仍是老龄化/人口结构。",
}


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


def eta_thresholds_by_stage(urban_pct: float,
                            base_healthy: float = 1.2, base_pump: float = 0.8):
    """
    ② 把净流向 η 的健康/抽水阈值，按"拟合成熟拐点"分档（calibration 驱动，不再拍脑袋）。
    依据：阶段分桶实测 urban_growth <40→2.81 / 40-60→2.26 / 60-75→1.19 / >75→0.99，
    且成熟拐点 ≈ urban% 88.7。城市化越高（自然增长越弱），同样"只出不进"越致命 → 抬升阈值。
    返回 (eta_healthy, eta_pump)。young(stage_factor≈1) → 原值；mature(≈0) → +0.2。
    """
    factor = stage_migration_factor(urban_pct)   # 1=年轻, 0=成熟
    uplift = 1.0 - factor
    return round(base_healthy + 0.2 * uplift, 3), round(base_pump + 0.2 * uplift, 3)


def regime_switch_forecast(urban_series: list, years: list, target_year: int,
                           mature_inflection: float = None, damping: float = None) -> float:
    """
    ③ 长视距"机制切换"预测：把 growth→0 的成熟拐点显式建模，跨年逐年积分，
       在 growth 机制与 mature/steady 机制间自动切换（解决单曲线 logistic 在长视距输给 drift 的问题）。
    urban_series/years: 已按年排序；用近端斜率作为当前增速。slope<0 视为已进入收缩机制（不设地板，允许继续下行）。
    """
    if len(urban_series) < 2:
        return urban_series[-1] if urban_series else float("nan")
    m = mature_inflection if mature_inflection is not None else CALIB.mature_urban_pct
    d = CALIB.trend_damping if damping is None else damping
    u_last = urban_series[-1]
    k = min(5, len(urban_series) - 1)
    slope = d * (u_last - urban_series[-1 - k]) / k            # 近端衰减斜率(%/yr)
    u = u_last
    t = years[-1]
    while t < target_year:
        if slope >= 0:
            # 机制硬切换：低于成熟拐点按衰减趋势增长，触顶即切入"稳态"(rate=0)，不再外推超饱和
            if u >= m:
                rate = 0.0
            else:
                step = slope
                if u + step > m:           # 跨年触顶，部分计入
                    step = m - u
                rate = step
        else:
            rate = slope   # 收缩机制：维持下行（可被外部修复政策打断）
        u = min(100.0, max(0.0, u + rate))
        t += 1
    return u
