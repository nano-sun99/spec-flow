#!/usr/bin/env python3
"""scripts/check_docs.py 与 scripts/check-docs.sh 的确定性单测（零外部依赖）。"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import specflow_meta  # noqa: E402

EXPECTED_META_EXPORTS = {
    "DELIVERY_TOPOLOGIES",
    "TYPE_LABELS",
    "STATUS_LABELS",
    "STATUS_LABELS_BY_TOPOLOGY",
    "LABEL_MIGRATION_MAP",
    "ALWAYS_READ_REFS",
    "CORE_BUDGETS",
    "STANDARDS_MAX_CHARS",
    "PLAYBOOK_MAX_CHARS",
    "OTHER_RULE_BUDGETS",
    "MAX_VISIBLE_LINE",
    "ALWAYS_READ_MAX",
    "OWNER_CHECKS",
    "OWNER_SECTION_GUARDS",
    "EXTRA_DOC_FILES",
    "TOP_REF_ENTRIES",
    "DEFAULT_RULE_PATHS",
    "DEFAULT_RULE_EXCLUDE",
    "EVAL_BASELINE_GAP_WARN",
    "SPECS_BACKLOG_MAX_ACTIVE",
    "discover_active_rule_files",
    "compute_rule_tree_fingerprint",
}


class CheckDocsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="test-check-docs-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_copy(self, name: str) -> Path:
        dst = self.tmp / name
        shutil.copytree(REPO_ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".DS_Store"))
        # 显式同步三件套脚本，确保临时假仓拥有完整独立的 check-docs.sh / check_docs.py / specflow_meta.py
        (dst / "scripts").mkdir(parents=True, exist_ok=True)
        for script_name in ("check-docs.sh", "check_docs.py", "specflow_meta.py"):
            shutil.copy2(SCRIPTS_DIR / script_name, dst / "scripts" / script_name)
        return dst

    def _run_docs(self, root: Path, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(root / "scripts" / "check-docs.sh")],
            cwd=cwd or root, text=True, capture_output=True, check=False,
        )

    # ① 现行主仓全绿、specflow_meta 精确 22 项导出、中性文案与跨 cwd 导入
    def test_real_repo_meta_exports_and_cross_cwd(self) -> None:
        public_names = {k for k in vars(specflow_meta) if not k.startswith("_")}
        self.assertEqual(public_names, EXPECTED_META_EXPORTS)
        self.assertEqual(set(specflow_meta.__all__), EXPECTED_META_EXPORTS)
        self.assertEqual(len(specflow_meta.__all__), 22)
        self.assertFalse(hasattr(specflow_meta, "TRANSITION_STUBS"))
        self.assertFalse(hasattr(specflow_meta, "_LEGACY_TRANSITION_STUBS"))

        # 拓扑与标签真身完整性
        self.assertEqual(set(specflow_meta.DELIVERY_TOPOLOGIES), {"none", "mainline", "three-tier", "staging"})
        self.assertEqual(len(specflow_meta.TYPE_LABELS), 8)
        self.assertEqual(len(specflow_meta.STATUS_LABELS), 8)
        self.assertEqual(
            {k: len(v) for k, v in specflow_meta.STATUS_LABELS_BY_TOPOLOGY.items()},
            {"none": 5, "mainline": 7, "three-tier": 8, "staging": 8},
        )
        self.assertEqual(len(specflow_meta.LABEL_MIGRATION_MAP), 8)
        self.assertEqual(specflow_meta.LABEL_MIGRATION_MAP["待验收"], "待验证")
        self.assertEqual(specflow_meta.LABEL_MIGRATION_MAP["type:fix"], "bug")

        # Wave 1 负例：references/v2/SKILL.md 已退役删除，discover_active_rule_files 与 DEFAULT_RULE_EXCLUDE 口径一致
        fp = specflow_meta.compute_rule_tree_fingerprint(REPO_ROOT)
        self.assertFalse((REPO_ROOT / "references/v2").exists())
        self.assertFalse((REPO_ROOT / "references/v2/SKILL.md").exists())
        self.assertNotIn("references/v2/SKILL.md", fp["active_files"])
        self.assertIn("references/README.md", fp["active_files"])
        self.assertEqual(specflow_meta.DEFAULT_RULE_EXCLUDE, ["references/40-cases/", "references/README.md"])

        # check_docs.py 不得硬编码旧路径 "references/26-review-contract.md"
        engine_src = (SCRIPTS_DIR / "check_docs.py").read_text(encoding="utf-8")
        self.assertNotIn("references/26-review-contract.md", engine_src)

        # 主仓 check-docs.sh 输出中性 owner 文案（无「5 选修」），且从无关 cwd 亦可跑通 check_docs.py
        p_sh = self._run_docs(REPO_ROOT, cwd=self.tmp)
        self.assertEqual(p_sh.returncode, 0, msg=p_sh.stdout + p_sh.stderr)
        self.assertTrue(p_sh.stdout.strip().endswith("绿"), msg=p_sh.stdout)
        self.assertNotIn("5 选修", p_sh.stdout)
        nav_count = len([p for p in specflow_meta.discover_active_rule_files(REPO_ROOT) if p != "SKILL.md"]) + (
            1 if (REPO_ROOT / "references/40-cases/INDEX.md").is_file() else 0
        )
        case_count = len([
            p for p in (REPO_ROOT / "references/40-cases").glob("*.md")
            if p.is_file() and p.name != "INDEX.md"
        ])
        self.assertIn(f"核心 owner 章节、{nav_count} 份导航与 {case_count} 份案例索引齐全", p_sh.stdout)

        p_py = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_docs.py")],
            cwd=self.tmp, text=True, capture_output=True, check=False,
        )
        self.assertEqual(p_py.returncode, 0, msg=p_py.stdout + p_py.stderr)
        self.assertTrue(p_py.stdout.strip().endswith("绿"), msg=p_py.stdout)

    # ② scripts/check-docs.sh 单文件预算（含嵌套 Playbook / 其余活跃规则）、必读核上限与防遮蔽 owner 守卫负例测试
    def test_check_docs_budget_and_owner_guards(self) -> None:
        # 1. 嵌套 Playbook 3,000 字分层预算（2,029 字挂链全绿、超 3,000 字拦截）+ .md 同名目录不崩溃（B-4）
        c1_ok = self._make_copy("cd_pb_ok")
        sub_pb_ok = c1_ok / "references/30-playbooks/sub/medium.md"
        sub_pb_ok.parent.mkdir(parents=True, exist_ok=True)
        sub_pb_ok.write_text("# Medium\n" + ("字" * 100 + "\n") * 20, encoding="utf-8")
        sk_ok = c1_ok / "SKILL.md"
        sk_ok.write_text(
            sk_ok.read_text(encoding="utf-8").replace(
                "[adr](references/25-standards/adr.md)",
                "[adr](references/25-standards/adr.md) · [m](references/30-playbooks/sub/medium.md)",
            ),
            encoding="utf-8",
        )
        p1_ok = self._run_docs(c1_ok)
        self.assertEqual(p1_ok.returncode, 0, msg=p1_ok.stdout)
        self.assertIn("[绿] 按需 Playbook 单文件预算全部达标（5 份，每份 ≤ 3,000 字）", p1_ok.stdout)
        self.assertNotIn("Playbook 超预算", p1_ok.stdout)
        self.assertNotIn("文档检查异常", p1_ok.stdout)

        c1 = self._make_copy("cd_pb")
        sub_pb = c1 / "references/30-playbooks/sub/huge.md"
        sub_pb.parent.mkdir(parents=True, exist_ok=True)
        sub_pb.write_text("# Huge\n" + ("字" * 100 + "\n") * 31, encoding="utf-8")
        (c1 / "references/30-playbooks/weird.md").mkdir(exist_ok=True)
        p1 = self._run_docs(c1)
        self.assertEqual(p1.returncode, 1, msg=p1.stdout)
        self.assertIn("Playbook 超预算", p1.stdout)
        self.assertIn("references/30-playbooks/sub/huge.md", p1.stdout)
        self.assertNotIn("文档检查异常", p1.stdout)

        # 2. 分层必读核：单文件仍在单文件护栏（4,500 字 / 110 行）内，但推高必读核超 16,500 仍必拦截；50-adapters 超 3,500 拦截（B-6）
        c2 = self._make_copy("cd_caps")
        cur_fp = specflow_meta.compute_rule_tree_fingerprint(REPO_ROOT)
        need_over = max(specflow_meta.ALWAYS_READ_MAX + 1 - cur_fp["always_read_chars"], 1)
        for rel_pad in ("references/10-stages.md", "references/20-decisions.md", "references/15-records.md"):
            if need_over <= 0:
                break
            p_pad = c2 / rel_pad
            cur_txt = p_pad.read_text(encoding="utf-8")
            cur_lines = len(cur_txt.splitlines())
            max_l, max_c = specflow_meta.CORE_BUDGETS[rel_pad]
            max_chunks = min((max_c - 1 - len(cur_txt)) // 101, max_l - 1 - cur_lines)
            if max_chunks > 0:
                chunks = min((need_over // 101) + 1, max_chunks)
                p_pad.write_text(cur_txt + "\n" + ("字" * 100 + "\n") * chunks, encoding="utf-8")
                need_over -= 1 + chunks * 101
        self.assertLessEqual(need_over, 0, msg="未能把必读核推超 16,500")
        p_adp = c2 / "references/50-adapters/README.md"
        p_adp.write_text(p_adp.read_text(encoding="utf-8") + "\n" + ("字" * 100 + "\n") * 10, encoding="utf-8")
        p2 = self._run_docs(c2)
        self.assertEqual(p2.returncode, 1, msg=p2.stdout)
        self.assertIn("核心层单文件预算全部达标", p2.stdout)
        self.assertIn("[红] 必读核字数", p2.stdout)
        self.assertIn("其余现行规则超预算", p2.stdout)
        self.assertIn("references/50-adapters/README.md", p2.stdout)
        self.assertNotIn("全部规则预算余量充足", p2.stdout)

        # 2b. L0 00-constitution 仍受 2,800 字严控拦截 + 超限不得误印「余量充足」+ L1/L2 单文件超 4,500 拦截
        c2_l0 = self._make_copy("cd_l0_cap")
        p_l0 = c2_l0 / "references/00-constitution.md"
        p_l0.write_text(p_l0.read_text(encoding="utf-8") + "\n" + ("字" * 100 + "\n") * 2, encoding="utf-8")
        p2_l0 = self._run_docs(c2_l0)
        self.assertEqual(p2_l0.returncode, 1, msg=p2_l0.stdout)
        self.assertIn("核心层超预算", p2_l0.stdout)
        self.assertIn("references/00-constitution.md", p2_l0.stdout)
        self.assertNotIn("全部规则预算余量充足", p2_l0.stdout)

        c2_core = self._make_copy("cd_core_cap")
        p_r15 = c2_core / "references/15-records.md"
        max_c = specflow_meta.CORE_BUDGETS["references/15-records.md"][1]
        cur_txt = p_r15.read_text(encoding="utf-8")
        chunks = max(((max_c - len(cur_txt)) // 101) + 2, 1)
        p_r15.write_text(cur_txt + "\n" + ("字" * 100 + "\n") * chunks, encoding="utf-8")
        p2_core = self._run_docs(c2_core)
        self.assertEqual(p2_core.returncode, 1, msg=p2_core.stdout)
        self.assertIn("核心层超预算", p2_core.stdout)
        self.assertIn("references/15-records.md", p2_core.stdout)

        # 3. 删 L0-7 正文「唯一推导」保留文末变更记录仍必报红（B-5）
        c3 = self._make_copy("cd_l07")
        p_con = c3 / "references/00-constitution.md"
        lines_c = p_con.read_text(encoding="utf-8").splitlines()
        new_lines = [l.replace("唯一推导", "自行处理") if l.startswith("- **边界**") else l for l in lines_c]
        p_con.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        p3 = self._run_docs(c3)
        self.assertEqual(p3.returncode, 1, msg=p3.stdout)
        self.assertIn("references/00-constitution.md L0-7 正文缺「唯一推导」", p3.stdout)

        # 4. 删 25-standards/review-contract 非围栏正文「review-prep.py」或把「已拍板决定不复审」挪进 HTML 注释均必报红（B-5）
        c4 = self._make_copy("cd_rev")
        p_rev = c4 / "references/25-standards/review-contract.md"
        txt_r = p_rev.read_text(encoding="utf-8")
        parts = txt_r.split("## 六、")
        parts[0] = parts[0].replace("review-prep.py", "prep-tool.py")
        parts[1] = parts[1].replace("已拍板决定不复审，", "") + "\n<!-- 已拍板决定不复审 -->\n"
        p_rev.write_text("## 六、".join(parts), encoding="utf-8")
        p4 = self._run_docs(c4)
        self.assertEqual(p4.returncode, 1, msg=p4.stdout)
        self.assertIn("非围栏正文缺「review-prep.py」", p4.stdout)
        self.assertIn("references/25-standards/review-contract.md §六派审模板缺「已拍板决定不复审」", p4.stdout)

        # 5. 删 SKILL「开 spec 必读」、spec-governance/review-contract「review-prep.py」或 split-planning 8 项必备词均必报红
        c5 = self._make_copy("cd_split_owners")
        p_sk = c5 / "SKILL.md"
        p_sk.write_text(p_sk.read_text(encoding="utf-8").replace("开 spec 必读", "多单才读"), encoding="utf-8")
        p_sg = c5 / "references/25-standards/spec-governance.md"
        p_sg.write_text(
            p_sg.read_text(encoding="utf-8")
            .replace("并行切分表四项阻断", "并行表说明")
            .replace("review-prep.py", "prep-tool.py"),
            encoding="utf-8",
        )
        p_rc = c5 / "references/25-standards/review-contract.md"
        p_rc.write_text(p_rc.read_text(encoding="utf-8").replace("review-prep.py", "prep-tool.py"), encoding="utf-8")
        p_sp = c5 / "references/25-standards/split-planning.md"
        p_sp.write_text(
            p_sp.read_text(encoding="utf-8")
            .replace("拆单三问", "不拆说明")
            .replace("1 项只归 1 单", "多单归属")
            .replace("同波次写入面真互斥", "同波次写入说明")
            .replace("Wave 0 底座供给完备", "底座说明")
            .replace("Wave 0 大体量可拆分", "底座体量说明")
            .replace("单内自足验收闭环", "单内验收说明")
            .replace("底座缺件熔断红线", "缺件说明")
            .replace("D3 改旧全组同步清点", "改旧刷新"),
            encoding="utf-8",
        )
        p5 = self._run_docs(c5)
        self.assertEqual(p5.returncode, 1, msg=p5.stdout)
        self.assertIn("SKILL.md 非围栏正文缺「开 spec 必读」", p5.stdout)
        self.assertIn("非围栏正文缺「并行切分表四项阻断」", p5.stdout)
        self.assertIn("references/25-standards/spec-governance.md 非围栏正文缺「review-prep.py」", p5.stdout)
        self.assertIn("references/25-standards/review-contract.md 非围栏正文缺「review-prep.py」", p5.stdout)
        self.assertIn("references/25-standards/split-planning.md 非围栏正文缺「拆单三问」", p5.stdout)
        self.assertIn("非围栏正文缺「1 项只归 1 单」", p5.stdout)
        self.assertIn("非围栏正文缺「同波次写入面真互斥」", p5.stdout)
        self.assertIn("非围栏正文缺「Wave 0 底座供给完备」", p5.stdout)
        self.assertIn("非围栏正文缺「Wave 0 大体量可拆分」", p5.stdout)
        self.assertIn("非围栏正文缺「单内自足验收闭环」", p5.stdout)
        self.assertIn("非围栏正文缺「底座缺件熔断红线」", p5.stdout)
        self.assertIn("非围栏正文缺「D3 改旧全组同步清点」", p5.stdout)

        # 5b. 把新增守卫词移入 YAML frontmatter / HTML 注释 / 围栏代码块同样必报红（防静默放行遮蔽绕过）
        c5b = self._make_copy("cd_split_owners_masked")
        p_sk_b = c5b / "SKILL.md"
        sk_head, sk_meta, sk_body = p_sk_b.read_text(encoding="utf-8").split("---", 2)
        self.assertIn("接入。\"", sk_meta)
        sk_meta = sk_meta.replace("接入。\"", "接入（开 spec 必读）。\"", 1)
        sk_body = sk_body.replace("开 spec 必读", "多单才读") + "\n<!-- 开 spec 必读 -->\n```text\n开 spec 必读\n```\n"
        p_sk_b.write_text(f"{sk_head}---{sk_meta}---{sk_body}", encoding="utf-8")
        p_sg_b = c5b / "references/25-standards/spec-governance.md"
        p_sg_b.write_text(
            p_sg_b.read_text(encoding="utf-8")
            .replace("并行切分表四项阻断", "并行表说明")
            .replace("review-prep.py", "prep-tool.py")
            + "\n<!-- 并行切分表四项阻断 review-prep.py -->\n",
            encoding="utf-8",
        )
        p_rc_b = c5b / "references/25-standards/review-contract.md"
        p_rc_b.write_text(
            p_rc_b.read_text(encoding="utf-8").replace("review-prep.py", "prep-tool.py")
            + "\n```text\nreview-prep.py\n```\n",
            encoding="utf-8",
        )
        p_sp_b = c5b / "references/25-standards/split-planning.md"
        p_sp_b.write_text(
            p_sp_b.read_text(encoding="utf-8")
            .replace("拆单三问", "不拆说明")
            .replace("Wave 0 底座供给完备", "底座说明")
            .replace("Wave 0 大体量可拆分", "底座体量说明")
            .replace("底座缺件熔断红线", "缺件说明")
            + "\n<!-- 拆单三问 Wave 0 底座供给完备 -->\n<!-- Wave 0 大体量可拆分 -->\n```text\n底座缺件熔断红线\n```\n",
            encoding="utf-8",
        )
        p5b = self._run_docs(c5b)
        self.assertEqual(p5b.returncode, 1, msg=p5b.stdout)
        self.assertIn("SKILL.md 非围栏正文缺「开 spec 必读」", p5b.stdout)
        self.assertIn("非围栏正文缺「并行切分表四项阻断」", p5b.stdout)
        self.assertIn("references/25-standards/spec-governance.md 非围栏正文缺「review-prep.py」", p5b.stdout)
        self.assertIn("references/25-standards/review-contract.md 非围栏正文缺「review-prep.py」", p5b.stdout)
        self.assertIn("references/25-standards/split-planning.md 非围栏正文缺「拆单三问」", p5b.stdout)
        self.assertIn("非围栏正文缺「Wave 0 底座供给完备」", p5b.stdout)
        self.assertIn("非围栏正文缺「Wave 0 大体量可拆分」", p5b.stdout)
        self.assertIn("非围栏正文缺「底座缺件熔断红线」", p5b.stdout)

        # 5c. 删 20-decisions「阻塞式」或「Wave」必报红
        c5c = self._make_copy("cd_decisions_wave_missing")
        p_dec_c = c5c / "references/20-decisions.md"
        p_dec_c.write_text(
            p_dec_c.read_text(encoding="utf-8")
            .replace("阻塞式", "弹窗")
            .replace("Wave", "批次"),
            encoding="utf-8",
        )
        p5c = self._run_docs(c5c)
        self.assertEqual(p5c.returncode, 1, msg=p5c.stdout)
        self.assertIn("references/20-decisions.md 非围栏正文缺「阻塞式」", p5c.stdout)
        self.assertIn("references/20-decisions.md 非围栏正文缺「Wave」", p5c.stdout)

        # 5d. 把 20-decisions 守卫词移入 HTML 注释或围栏代码块同样必报红
        c5d = self._make_copy("cd_decisions_wave_masked")
        p_dec_d = c5d / "references/20-decisions.md"
        p_dec_d.write_text(
            p_dec_d.read_text(encoding="utf-8")
            .replace("阻塞式", "弹窗")
            .replace("Wave", "批次")
            + "\n<!-- 阻塞式 -->\n```text\nWave\n```\n",
            encoding="utf-8",
        )
        p5d = self._run_docs(c5d)
        self.assertEqual(p5d.returncode, 1, msg=p5d.stdout)
        self.assertIn("references/20-decisions.md 非围栏正文缺「阻塞式」", p5d.stdout)
        self.assertIn("references/20-decisions.md 非围栏正文缺「Wave」", p5d.stdout)

        # 5e. 删 hive-critique / parent-issue / split-planning 新增守卫词必报红
        c5e = self._make_copy("cd_hive_owners_missing")
        p_hc_e = c5e / "references/25-standards/hive-critique.md"
        p_hc_e.write_text(
            p_hc_e.read_text(encoding="utf-8")
            .replace("三拍节奏", "三步节奏")
            .replace("Critic Brief", "评审摘要")
            .replace("暂不做", "延后处理")
            .replace("不冒充", "不替代")
            .replace("排除理由", "跳过原因"),
            encoding="utf-8",
        )
        p_pi_e = c5e / "references/25-standards/parent-issue.md"
        p_pi_e.write_text(
            p_pi_e.read_text(encoding="utf-8")
            .replace("单内自治", "跨单共写")
            .replace("Wave", "批次")
            .replace("subIssues", "child_list")
            .replace("blockedBy", "dep_list"),
            encoding="utf-8",
        )
        p_sp_e = c5e / "references/25-standards/split-planning.md"
        p_sp_e.write_text(
            p_sp_e.read_text(encoding="utf-8").replace("Execution Worker Brief", "工蜂指令"),
            encoding="utf-8",
        )
        p5e = self._run_docs(c5e)
        self.assertEqual(p5e.returncode, 1, msg=p5e.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「三拍节奏」", p5e.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「Critic Brief」", p5e.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「暂不做」", p5e.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「不冒充」", p5e.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「排除理由」", p5e.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「单内自治」", p5e.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「Wave」", p5e.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「subIssues」", p5e.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「blockedBy」", p5e.stdout)
        self.assertIn("references/25-standards/split-planning.md 非围栏正文缺「Execution Worker Brief」", p5e.stdout)

        # 5f. 把 hive-critique / parent-issue / split-planning 新增守卫词移入 HTML 注释或围栏代码块同样必报红
        c5f = self._make_copy("cd_hive_owners_masked")
        p_hc_f = c5f / "references/25-standards/hive-critique.md"
        p_hc_f.write_text(
            p_hc_f.read_text(encoding="utf-8")
            .replace("三拍节奏", "三步节奏")
            .replace("Critic Brief", "评审摘要")
            .replace("暂不做", "延后处理")
            .replace("不冒充", "不替代")
            .replace("排除理由", "跳过原因")
            + "\n<!-- 三拍节奏 Critic Brief 排除理由 -->\n```text\n暂不做 不冒充\n```\n",
            encoding="utf-8",
        )
        p_pi_f = c5f / "references/25-standards/parent-issue.md"
        p_pi_f.write_text(
            p_pi_f.read_text(encoding="utf-8")
            .replace("单内自治", "跨单共写")
            .replace("Wave", "批次")
            .replace("subIssues", "child_list")
            .replace("blockedBy", "dep_list")
            + "\n<!-- 单内自治 subIssues blockedBy -->\n```text\nWave\n```\n",
            encoding="utf-8",
        )
        p_sp_f = c5f / "references/25-standards/split-planning.md"
        p_sp_f.write_text(
            p_sp_f.read_text(encoding="utf-8").replace("Execution Worker Brief", "工蜂指令")
            + "\n<!-- Execution Worker Brief -->\n```text\nExecution Worker Brief\n```\n",
            encoding="utf-8",
        )
        p5f = self._run_docs(c5f)
        self.assertEqual(p5f.returncode, 1, msg=p5f.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「三拍节奏」", p5f.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「Critic Brief」", p5f.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「暂不做」", p5f.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「不冒充」", p5f.stdout)
        self.assertIn("references/25-standards/hive-critique.md 非围栏正文缺「排除理由」", p5f.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「单内自治」", p5f.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「Wave」", p5f.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「subIssues」", p5f.stdout)
        self.assertIn("references/25-standards/parent-issue.md 非围栏正文缺「blockedBy」", p5f.stdout)
        self.assertIn("references/25-standards/split-planning.md 非围栏正文缺「Execution Worker Brief」", p5f.stdout)

        # 5g. 删 15-records 全部 6 项 OWNER_CHECKS 守卫词必报红
        c5g = self._make_copy("cd_records_owners_missing")
        p_r15_g = c5g / "references/15-records.md"
        p_r15_g.write_text(
            p_r15_g.read_text(encoding="utf-8")
            .replace("获批依据", "依据说明")
            .replace("预期交付", "交付说明")
            .replace("四种载体", "四类媒介")
            .replace("原生关联", "双端登记")
            .replace("替换式变更载体处置表", "变更媒介处置说明")
            .replace("观察式例外", "观察豁免规则"),
            encoding="utf-8",
        )
        p5g = self._run_docs(c5g)
        self.assertEqual(p5g.returncode, 1, msg=p5g.stdout)
        for tok in ("获批依据", "预期交付", "四种载体", "原生关联", "替换式变更载体处置表", "观察式例外"):
            self.assertIn(f"references/15-records.md 非围栏正文缺「{tok}」", p5g.stdout)

        # 5h. 把 15-records 守卫词移入 HTML 注释或围栏代码块同样必报红
        c5h = self._make_copy("cd_records_owners_masked")
        p_r15_h = c5h / "references/15-records.md"
        p_r15_h.write_text(
            p_r15_h.read_text(encoding="utf-8")
            .replace("获批依据", "依据说明")
            .replace("预期交付", "交付说明")
            .replace("四种载体", "四类媒介")
            .replace("原生关联", "双端登记")
            .replace("替换式变更载体处置表", "变更媒介处置说明")
            .replace("观察式例外", "观察豁免规则")
            + "\n<!-- 获批依据 预期交付 四种载体 -->\n```text\n原生关联 替换式变更载体处置表 观察式例外\n```\n",
            encoding="utf-8",
        )
        p5h = self._run_docs(c5h)
        self.assertEqual(p5h.returncode, 1, msg=p5h.stdout)
        for tok in ("获批依据", "预期交付", "四种载体", "原生关联", "替换式变更载体处置表", "观察式例外"):
            self.assertIn(f"references/15-records.md 非围栏正文缺「{tok}」", p5h.stdout)

        # 5i. 删 hive-delivery 全部 8 项与 review-contract 守卫词（Pre-existing/重画/review-prep.py）必报红
        c5i = self._make_copy("cd_hive_delivery_missing")
        p_hd_i = c5i / "references/25-standards/hive-delivery.md"
        p_hd_i.write_text(
            p_hd_i.read_text(encoding="utf-8")
            .replace("交付宪章", "交付约定")
            .replace("上下文工程师", "调度助手")
            .replace("重画", "重写")
            .replace("consult-arbiter.py", "ctrl.py")
            .replace("wave-ready.py", "queue.py")
            .replace("Park-and-Drain", "park_wait")
            .replace("max_rewrites", "max_retry")
            .replace("match-head-commit", "head-pin"),
            encoding="utf-8",
        )
        p_rc_i = c5i / "references/25-standards/review-contract.md"
        p_rc_i.write_text(
            p_rc_i.read_text(encoding="utf-8")
            .replace("Pre-existing", "存量老问题")
            .replace("重画", "重写")
            .replace("review-prep.py", "prep-tool.py"),
            encoding="utf-8",
        )
        p5i = self._run_docs(c5i)
        self.assertEqual(p5i.returncode, 1, msg=p5i.stdout)
        for tok in ("交付宪章", "上下文工程师", "重画", "consult-arbiter.py", "wave-ready.py", "Park-and-Drain", "max_rewrites", "match-head-commit"):
            self.assertIn(f"references/25-standards/hive-delivery.md 非围栏正文缺「{tok}」", p5i.stdout)
        for tok in ("Pre-existing", "重画", "review-prep.py"):
            self.assertIn(f"references/25-standards/review-contract.md 非围栏正文缺「{tok}」", p5i.stdout)

        # 5j. 把 hive-delivery 与 review-contract 守卫词移入 HTML 注释或围栏代码块同样必报红
        c5j = self._make_copy("cd_hive_delivery_masked")
        p_hd_j = c5j / "references/25-standards/hive-delivery.md"
        p_hd_j.write_text(
            p_hd_j.read_text(encoding="utf-8")
            .replace("交付宪章", "交付约定")
            .replace("上下文工程师", "调度助手")
            .replace("重画", "重写")
            .replace("consult-arbiter.py", "ctrl.py")
            .replace("wave-ready.py", "queue.py")
            .replace("Park-and-Drain", "park_wait")
            .replace("max_rewrites", "max_retry")
            .replace("match-head-commit", "head-pin")
            + "\n<!-- 交付宪章 上下文工程师 max_rewrites Park-and-Drain -->\n```text\n重画 consult-arbiter.py wave-ready.py match-head-commit\n```\n",
            encoding="utf-8",
        )
        p_rc_j = c5j / "references/25-standards/review-contract.md"
        p_rc_j.write_text(
            p_rc_j.read_text(encoding="utf-8")
            .replace("Pre-existing", "存量老问题")
            .replace("重画", "重写")
            .replace("review-prep.py", "prep-tool.py")
            + "\n<!-- Pre-existing review-prep.py -->\n```text\n重画 review-prep.py\n```\n",
            encoding="utf-8",
        )
        p5j = self._run_docs(c5j)
        self.assertEqual(p5j.returncode, 1, msg=p5j.stdout)
        for tok in ("交付宪章", "上下文工程师", "重画", "consult-arbiter.py", "wave-ready.py", "Park-and-Drain", "max_rewrites", "match-head-commit"):
            self.assertIn(f"references/25-standards/hive-delivery.md 非围栏正文缺「{tok}」", p5j.stdout)
        for tok in ("Pre-existing", "重画", "review-prep.py"):
            self.assertIn(f"references/25-standards/review-contract.md 非围栏正文缺「{tok}」", p5j.stdout)

        # 6. 90% 预算黄灯预警：正例（Playbook ~93% + SKILL 54/60 行 + 百分比不进位到 100%）与全仓 <90% 信息行
        c6 = self._make_copy("cd_warn90")
        p_pb_warn = c6 / "references/30-playbooks/direct.md"
        cur_pb = p_pb_warn.read_text(encoding="utf-8")
        pad_chunks = max((int(specflow_meta.PLAYBOOK_MAX_CHARS * 0.93) - len(cur_pb)) // 101, 1)
        p_pb_warn.write_text(
            cur_pb + "\n" + ("字" * 100 + "\n") * pad_chunks,
            encoding="utf-8",
        )
        p6 = self._run_docs(c6)
        self.assertEqual(p6.returncode, 0, msg=p6.stdout)
        warn_line = next((l for l in p6.stdout.splitlines() if l.startswith("[黄] 预算预警")), "")
        self.assertTrue(warn_line, msg=p6.stdout)
        self.assertIn("references/30-playbooks/direct.md", warn_line)
        self.assertNotIn("references/25-standards/review-contract.md", warn_line)
        self.assertNotIn("SKILL.md正文", warn_line)
        self.assertNotIn("100.0%", warn_line)
        self.assertNotIn("100%)", warn_line)
        self.assertTrue(p6.stdout.strip().endswith("绿"), msg=p6.stdout)

        # 6b. SKILL.md 行数达精确 90%（54/60 行）而字数 <90% 时仍须报黄灯；超 60 行报红时不得叠加黄灯
        c6_sk_warn = self._make_copy("cd_warn90_skill_lines")
        p_sk_w = c6_sk_warn / "SKILL.md"
        sk_w_lines = p_sk_w.read_text(encoding="utf-8").splitlines()
        p_sk_w.write_text("\n".join(sk_w_lines + [""] * (54 - len(sk_w_lines))) + "\n", encoding="utf-8")
        p6_sw = self._run_docs(c6_sk_warn)
        self.assertEqual(p6_sw.returncode, 0, msg=p6_sw.stdout)
        warn_sw = next((l for l in p6_sw.stdout.splitlines() if l.startswith("[黄] 预算预警")), "")
        self.assertIn("SKILL.md正文(54/60行", warn_sw)
        self.assertIn("90.0%", warn_sw)

        c6_sk_red = self._make_copy("cd_warn90_skill_red")
        p_sk_r = c6_sk_red / "SKILL.md"
        sk_r_lines = p_sk_r.read_text(encoding="utf-8").splitlines()
        p_sk_r.write_text("\n".join(sk_r_lines + ["a" * 10] * (61 - len(sk_r_lines))) + "\n", encoding="utf-8")
        p6_sr = self._run_docs(c6_sk_red)
        self.assertEqual(p6_sr.returncode, 1, msg=p6_sr.stdout)
        warn_sr = next((l for l in p6_sr.stdout.splitlines() if l.startswith("[黄] 预算预警")), "")
        self.assertNotIn("SKILL.md正文", warn_sr)

        # 6c. 全部规则与必读核均 < 90% 时不输出 [黄] 预算预警，准确输出「全部规则预算余量充足（均 < 90%）」
        c6_clean = self._make_copy("cd_warn90_clean")
        p_tr = c6_clean / "references/00-constitution.md"
        kept = [
            l for l in p_tr.read_text(encoding="utf-8").splitlines()
            if l.startswith("#") or "唯一推导" in l
        ]
        p_tr.write_text("\n".join(kept) + "\n", encoding="utf-8")
        p6_cl = self._run_docs(c6_clean)
        self.assertEqual(p6_cl.returncode, 0, msg=p6_cl.stdout)
        self.assertNotIn("[黄] 预算预警", p6_cl.stdout)
        self.assertIn("[信息] 全部规则预算余量充足（均 < 90%）", p6_cl.stdout)

    # ③ 机械化防腐预警 1：Eval 基线欠账 [黄] 预警（正例 / 负例 / 无基线 / 日期排序）
    def test_eval_baseline_gap_yellow_warning(self) -> None:
        # 1) 差值刚好 == EVAL_BASELINE_GAP_WARN (5) → 输出 [黄] 预警且退出码 0 末行绿
        c_warn5 = self._make_copy("cd_eval_warn5")
        bdir = c_warn5 / "evals" / "baselines"
        for f in bdir.glob("*.json"):
            f.unlink()
        scenario_count = len(list((c_warn5 / "evals" / "scenarios").glob("*.json")))
        covered_warn5 = scenario_count - specflow_meta.EVAL_BASELINE_GAP_WARN
        (bdir / "2026-12-01-old.json").write_text(
            json.dumps({"results": [{"id": f"s-{i}", "status": "pass"} for i in range(scenario_count)]}),
            encoding="utf-8",
        )
        # 按文件名日期排序取最新（2026-12-10），故意让最新基线仅覆盖 scenario_count - 5
        (bdir / "2026-12-10-latest.json").write_text(
            json.dumps({"results": [{"id": f"s-{i}", "status": "pass"} for i in range(covered_warn5)]}),
            encoding="utf-8",
        )
        p_w5 = self._run_docs(c_warn5)
        self.assertEqual(p_w5.returncode, 0, msg=p_w5.stdout)
        self.assertTrue(p_w5.stdout.strip().endswith("绿"), msg=p_w5.stdout)
        self.assertIn("[黄] Eval 基线欠账预警", p_w5.stdout)
        self.assertIn("2026-12-10-latest.json", p_w5.stdout)

        # 2) 无基线文件 → 同样输出 [黄] 预警且退出码 0
        c_empty = self._make_copy("cd_eval_empty")
        for f in (c_empty / "evals" / "baselines").glob("*.json"):
            f.unlink()
        p_em = self._run_docs(c_empty)
        self.assertEqual(p_em.returncode, 0, msg=p_em.stdout)
        self.assertTrue(p_em.stdout.strip().endswith("绿"), msg=p_em.stdout)
        self.assertIn("[黄] Eval 基线欠账预警", p_em.stdout)
        self.assertIn("尚无基线文件", p_em.stdout)

        # 3) 差值 == 4 (< 5) 且旧基线覆盖少但最新基线覆盖够 → 不得触发 [黄] Eval 基线欠账预警
        c_ok4 = self._make_copy("cd_eval_ok4")
        bdir_ok = c_ok4 / "evals" / "baselines"
        for f in bdir_ok.glob("*.json"):
            f.unlink()
        (bdir_ok / "2026-11-01-stale.json").write_text(json.dumps({"results": []}), encoding="utf-8")
        (bdir_ok / "2026-12-15-fresh.json").write_text(
            json.dumps({"results": [{"id": f"s-{i}", "status": "pass"} for i in range(scenario_count - 4)]}),
            encoding="utf-8",
        )
        p_ok4 = self._run_docs(c_ok4)
        self.assertEqual(p_ok4.returncode, 0, msg=p_ok4.stdout)
        self.assertNotIn("[黄] Eval 基线欠账预警", p_ok4.stdout)

        # 4) evals/baselines/ 目录缺失 → 仅输出 [黄] 预警且不置红
        c_nobdir = self._make_copy("cd_eval_nobdir")
        shutil.rmtree(c_nobdir / "evals" / "baselines")
        p_nb = self._run_docs(c_nobdir)
        self.assertEqual(p_nb.returncode, 0, msg=p_nb.stdout)
        self.assertTrue(p_nb.stdout.strip().endswith("绿"), msg=p_nb.stdout)
        self.assertIn("[黄] Eval 基线欠账预警", p_nb.stdout)
        self.assertIn("尚无基线文件", p_nb.stdout)

        # 5) 最新基线 JSON 损坏 / 缺 results 键 → 仅输出 [黄] 预警且不置红
        c_corrupt = self._make_copy("cd_eval_corrupt")
        bdir_c = c_corrupt / "evals" / "baselines"
        for f in bdir_c.glob("*.json"):
            f.unlink()
        (bdir_c / "2026-12-17.json").write_text("{not valid json", encoding="utf-8")
        p_cor = self._run_docs(c_corrupt)
        self.assertEqual(p_cor.returncode, 0, msg=p_cor.stdout)
        self.assertTrue(p_cor.stdout.strip().endswith("绿"), msg=p_cor.stdout)
        self.assertIn("[黄] Eval 基线欠账预警", p_cor.stdout)
        self.assertIn("无法解析", p_cor.stdout)

        (bdir_c / "2026-12-17.json").write_text(json.dumps({"summary": {}}), encoding="utf-8")
        p_nores = self._run_docs(c_corrupt)
        self.assertEqual(p_nores.returncode, 0, msg=p_nores.stdout)
        self.assertTrue(p_nores.stdout.strip().endswith("绿"), msg=p_nores.stdout)
        self.assertIn("[黄] Eval 基线欠账预警", p_nores.stdout)
        self.assertIn("无法解析", p_nores.stdout)

        # 6) 纯日期 YYYY-MM-DD.json、YYYY-MM-DD-<slug>.json 与非日期命名 zzz-manual.json 混排，最新日期优先
        c_mix_warn = self._make_copy("cd_eval_mix_warn")
        bdir_mw = c_mix_warn / "evals" / "baselines"
        for f in bdir_mw.glob("*.json"):
            f.unlink()
        (bdir_mw / "zzz-manual.json").write_text(
            json.dumps({"results": [{"id": f"s-{i}", "status": "pass"} for i in range(scenario_count)]}),
            encoding="utf-8",
        )
        (bdir_mw / "2026-11-27-old.json").write_text(
            json.dumps({"results": [{"id": f"s-{i}", "status": "pass"} for i in range(scenario_count)]}),
            encoding="utf-8",
        )
        (bdir_mw / "2026-12-17.json").write_text(
            json.dumps({"results": [{"id": f"s-{i}", "status": "pass"} for i in range(covered_warn5)]}),
            encoding="utf-8",
        )
        p_mw = self._run_docs(c_mix_warn)
        self.assertEqual(p_mw.returncode, 0, msg=p_mw.stdout)
        self.assertTrue(p_mw.stdout.strip().endswith("绿"), msg=p_mw.stdout)
        self.assertIn("[黄] Eval 基线欠账预警", p_mw.stdout)
        self.assertIn("2026-12-17.json", p_mw.stdout)

        (bdir_mw / "zzz-manual.json").write_text(json.dumps({"results": []}), encoding="utf-8")
        (bdir_mw / "2026-11-27-old.json").write_text(json.dumps({"results": []}), encoding="utf-8")
        (bdir_mw / "2026-12-17.json").write_text(
            json.dumps({"results": [{"id": f"s-{i}", "status": "pass"} for i in range(scenario_count)]}),
            encoding="utf-8",
        )
        p_mok = self._run_docs(c_mix_warn)
        self.assertEqual(p_mok.returncode, 0, msg=p_mok.stdout)
        self.assertNotIn("[黄] Eval 基线欠账预警", p_mok.stdout)

    # ④ 机械化防腐预警 2：活跃 docs/specs/*.md 滞留 [黄] 预警（> 3 预警列列表/前 5 份；≤ 3 忽略 archive/子目录/非 .md）
    def test_specs_backlog_yellow_warning(self) -> None:
        # 1) 顶层仅 3 份 + archive/ 10 份 + 嵌套 sub/*.md + 顶层非 .md → 不得触发预警
        c_ok3 = self._make_copy("cd_specs_ok3")
        sdir_ok = c_ok3 / "docs" / "specs"
        for f in list(sdir_ok.glob("*.md")):
            f.unlink()
        for i in range(1, 4):
            (sdir_ok / f"2026-12-0{i}-active.md").write_text("# active\n", encoding="utf-8")
        (sdir_ok / "notes.txt").write_text("non-md\n", encoding="utf-8")
        (sdir_ok / "meta.json").write_text("{}\n", encoding="utf-8")
        (sdir_ok / "sub").mkdir(parents=True, exist_ok=True)
        for i in range(5):
            (sdir_ok / "sub" / f"nested-{i}.md").write_text("# nested\n", encoding="utf-8")
        (sdir_ok / "archive").mkdir(parents=True, exist_ok=True)
        for i in range(10):
            (sdir_ok / "archive" / f"2026-09-0{i}-old.md").write_text("# archived\n", encoding="utf-8")
        p_ok3 = self._run_docs(c_ok3)
        self.assertEqual(p_ok3.returncode, 0, msg=p_ok3.stdout)
        self.assertNotIn("[黄] 活跃规格滞留预警", p_ok3.stdout)

        # 2) 顶层刚好 4 份 + 嵌套 sub/*.md + 顶层非 .md → 触发「列表：」分支，只计顶层 4 份
        c_warn4 = self._make_copy("cd_specs_warn4")
        sdir_w4 = c_warn4 / "docs" / "specs"
        for f in list(sdir_w4.glob("*.md")):
            f.unlink()
        for i in range(1, 5):
            (sdir_w4 / f"2026-12-0{i}-four.md").write_text("# active\n", encoding="utf-8")
        (sdir_w4 / "extra.txt").write_text("non-md\n", encoding="utf-8")
        (sdir_w4 / "sub").mkdir(parents=True, exist_ok=True)
        (sdir_w4 / "sub" / "nested-ignored.md").write_text("# nested\n", encoding="utf-8")
        p_w4 = self._run_docs(c_warn4)
        self.assertEqual(p_w4.returncode, 0, msg=p_w4.stdout)
        self.assertTrue(p_w4.stdout.strip().endswith("绿"), msg=p_w4.stdout)
        warn_line4 = next((l for l in p_w4.stdout.splitlines() if l.startswith("[黄] 活跃规格滞留预警")), "")
        self.assertTrue(warn_line4, msg=p_w4.stdout)
        self.assertIn("现有 4 份未归档规格", warn_line4)
        self.assertIn("；列表：", warn_line4)
        self.assertNotIn("前 5 份：", warn_line4)
        for i in range(1, 5):
            self.assertIn(f"2026-12-0{i}-four.md", warn_line4)
        self.assertNotIn("extra.txt", warn_line4)
        self.assertNotIn("nested-ignored.md", warn_line4)

        # 3) 顶层 6 份 → 触发 [黄] 预警并只列前 5 份文件名，退出码仍为 0 末行绿
        c_warn6 = self._make_copy("cd_specs_warn6")
        sdir_w = c_warn6 / "docs" / "specs"
        for f in list(sdir_w.glob("*.md")):
            f.unlink()
        for i in range(1, 7):
            (sdir_w / f"2026-12-0{i}-spec.md").write_text("# active\n", encoding="utf-8")
        p_w6 = self._run_docs(c_warn6)
        self.assertEqual(p_w6.returncode, 0, msg=p_w6.stdout)
        self.assertTrue(p_w6.stdout.strip().endswith("绿"), msg=p_w6.stdout)
        warn_line = next((l for l in p_w6.stdout.splitlines() if l.startswith("[黄] 活跃规格滞留预警")), "")
        self.assertTrue(warn_line, msg=p_w6.stdout)
        self.assertIn("前 5 份：", warn_line)
        for i in range(1, 6):
            self.assertIn(f"2026-12-0{i}-spec.md", warn_line)
        self.assertNotIn("2026-12-06-spec.md", warn_line)

    # ⑤ references/25-standards/*.md 按 STANDARDS_MAX_CHARS (5,000 字) 90% 预警与超限拦截
    def test_standards_dir_budget_support(self) -> None:
        c_std = self._make_copy("cd_standards")
        std_file = c_std / "references/25-standards/demo.md"
        std_file.parent.mkdir(parents=True, exist_ok=True)
        std_file.write_text("# Demo Standard\n" + ("字" * 100 + "\n") * 45, encoding="utf-8")
        sk = c_std / "SKILL.md"
        sk.write_text(
            sk.read_text(encoding="utf-8").replace(
                "[adr](references/25-standards/adr.md)",
                "[adr](references/25-standards/adr.md) · [std](references/25-standards/demo.md)",
            ),
            encoding="utf-8",
        )
        p_warn = self._run_docs(c_std)
        self.assertEqual(p_warn.returncode, 0, msg=p_warn.stdout)
        warn_line = next((l for l in p_warn.stdout.splitlines() if l.startswith("[黄] 预算预警")), "")
        self.assertIn("references/25-standards/demo.md", warn_line)

        std_file.write_text("# Demo Standard\n" + ("字" * 100 + "\n") * 51, encoding="utf-8")
        p_over = self._run_docs(c_std)
        self.assertEqual(p_over.returncode, 1, msg=p_over.stdout)
        self.assertIn("其余现行规则超预算", p_over.stdout)
        self.assertIn("references/25-standards/demo.md", p_over.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
