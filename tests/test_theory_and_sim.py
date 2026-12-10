import unittest
from src.core.primitives import M_UNITS, E_UNITS, UnitCard, FunctionCategory, validate_unit_combination
from src.core.qi_ledger import FiveSamenessProfile, QiLedger, QiLedgerRow, series_qi, parallel_qi
from src.core.board_weiqi import HandBudget
from src.models.level2_catalog import LEVEL2_MODELS
from src.models.level3_systems import LEVEL3_SYSTEMS
from src.simulation.experiments import (
    run_experiment_t9_5year,
    run_experiment_t2_gradient,
    run_experiment_t1_watershed,
    run_experiment_star_vs_grid,
    run_catalog_audit_and_diagnostics,
)


class TestTheoryAndSimulation(unittest.TestCase):
    def test_unit_cards_and_rules(self):
        self.assertEqual(len(M_UNITS), 14)
        self.assertEqual(len(E_UNITS), 8)
        for uid, card in {**M_UNITS, **E_UNITS}.items():
            ok, missing = card.check_completeness()
            self.assertTrue(ok, f"{uid} 缺栏: {missing}")

        # 规则一：缺栏降级
        incomplete = UnitCard(unit_id="M99", name="残缺", unit_type="M", function_category=FunctionCategory.INFO_DECISION)
        res = validate_unit_combination(["M99", "M3", "M5", "M9"], ["E1", "E5"], {"M99": incomplete})
        self.assertFalse(res["valid_model"])
        self.assertIn("M99", res["rule1_incomplete_cards"])

        # 规则三：超过5M+4E
        res_limit = validate_unit_combination(["M1", "M2", "M3", "M5", "M6", "M9"], ["E1", "E5"])
        self.assertTrue(res_limit["rule3_exceeds_limit_5M_4E"])

    def test_all_34_level2_and_12_level3(self):
        self.assertEqual(len(LEVEL2_MODELS), 34)
        self.assertEqual(len(LEVEL3_SYSTEMS), 12)
        audit = run_catalog_audit_and_diagnostics()
        self.assertEqual(audit["level2_valid_after_MEM_reconstruction"], 34)

    def test_qi_ledger_five_sameness_and_arithmetic(self):
        p1 = FiveSamenessProfile("专债A", "平台P", "通道1", "买方X", "2026")
        p2 = FiveSamenessProfile("专债A", "平台Q", "通道2", "买方Y", "2026")
        p3 = FiveSamenessProfile("市场B", "合作社", "通道3", "买方Z", "2027")

        r1 = QiLedgerRow("R1", "E1", "渠道1", 80, 0.2, 6, 36, p1)
        r2 = QiLedgerRow("R2", "E1", "渠道2", 60, 0.2, 12, 24, p2)
        r3 = QiLedgerRow("R3", "E1", "渠道3", 50, 0.2, 6, 48, p3)

        c_ser, t_ser = series_qi([r1, r2])
        self.assertEqual(c_ser, 60)
        self.assertEqual(t_ser, 18)

        c_par_fail, _ = parallel_qi([r1, r2])
        self.assertEqual(c_par_fail, 80)  # 同源取max

        c_par_ok, _ = parallel_qi([r1, r3])
        self.assertEqual(c_par_ok, 130)  # 异源相加

    def test_hand_budget(self):
        hb = HandBudget(annual_disposable_capital=2400, avg_project_annual_cost=800, org_bandwidth=4, approval_bandwidth=2, active_projects_count=3)
        self.assertEqual(hb.max_hands, 2)
        self.assertTrue(hb.is_overcommitted)

    def test_simulation_experiments(self):
        df_ok, df_bad, siphons = run_experiment_t9_5year()
        self.assertLess(df_ok["town_rent"].iloc[-1], df_bad["town_rent"].iloc[-1])
        self.assertGreater(df_ok["village_fiscal"].iloc[-1], df_bad["village_fiscal"].iloc[-1])
        self.assertTrue(siphons["siphon_ok"]["all_gates_pass"])
        self.assertFalse(siphons["siphon_bad"]["all_gates_pass"])

        df_cont, df_break = run_experiment_t2_gradient()
        self.assertGreater(df_cont["mid_pop"].iloc[-1], df_break["mid_pop"].iloc[-1])

        df_trap, df_fix = run_experiment_t1_watershed()
        self.assertGreater(df_fix["up_eco"].iloc[-1], df_trap["up_eco"].iloc[-1])

        star_grid = run_experiment_star_vs_grid()
        self.assertFalse(star_grid["star"]["stress_tests"]["overall_pass"])
        self.assertTrue(star_grid["grid"]["stress_tests"]["overall_pass"])


if __name__ == "__main__":
    unittest.main()
