#!/usr/bin/env python3
import os
import json
import re
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RiskNormalizer:
    def __init__(self, analyzed_dir: str = "data/analyzed", output_dir: str = "data/normalized"):
        self.analyzed_dir = Path(analyzed_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Normalization mappings
        self.risk_name_mappings = {
            "架空売上": "売上不正",
            "循環取引": "売上不正",
            "売上の過大計上": "売上不正",
            "売上の前倒し": "売上不正",
            "粉飾決算": "会計不正",
            "決算操作": "会計不正",
            "品質データ改ざん": "品質不正",
            "検査データ偽装": "品質不正",
            "パワーハラスメント": "ハラスメント",
            "セクシャルハラスメント": "ハラスメント",
            "パワハラ": "ハラスメント",
            "セクハラ": "ハラスメント",
            "個人情報漏洩": "情報漏洩",
            "機密情報流出": "情報漏洩",
            "不正アクセス": "情報セキュリティ違反",
            "内部統制不備": "内部統制機能不全",
            "監査機能不全": "監査機能形骸化"
        }

        # Trigger normalization
        self.trigger_mappings = {
            "架空": "架空計上",
            "水増し": "水増し計上",
            "過大": "過大計上",
            "過少": "過少計上",
            "偽装": "偽装・隠蔽",
            "隠蔽": "偽装・隠蔽",
            "改ざん": "データ改ざん",
            "改変": "データ改ざん",
            "虚偽": "虚偽報告",
            "付替え": "費用付替え",
            "飛ばし": "損失飛ばし"
        }

        # Countermeasure patterns
        self.countermeasure_patterns = {
            "内部統制強化": ["統制", "強化", "整備", "構築"],
            "監査機能強化": ["監査", "独立", "実査", "確認"],
            "教育・研修強化": ["教育", "研修", "周知", "徹底"],
            "規程整備": ["規程", "ルール", "規則", "基準"],
            "モニタリング強化": ["モニタリング", "監視", "チェック", "確認"],
            "組織改革": ["組織", "体制", "改革", "見直し"],
            "評価制度見直し": ["評価", "KPI", "目標", "インセンティブ"],
            "コミュニケーション改善": ["報告", "連絡", "相談", "情報共有"],
            "システム導入": ["システム", "自動", "デジタル", "IT"],
            "第三者委員会設置": ["第三者", "外部", "独立", "委員会"]
        }

        self.risk_id_counter = 1

    def normalize_risks(self, risks: List[Dict]) -> List[Dict]:
        """Normalize risk data"""
        normalized_risks = []
        risk_groups = defaultdict(list)

        for risk in risks:
            # Normalize categories
            normalized_categories = []
            for cat in risk.get("categories", []):
                if cat and cat != "その他":
                    normalized_categories.append(cat)

            if not normalized_categories:
                normalized_categories = ["その他"]

            # Normalize triggers
            normalized_triggers = []
            for trigger in risk.get("triggers", []):
                norm_trigger = self.trigger_mappings.get(trigger, trigger)
                if norm_trigger not in normalized_triggers:
                    normalized_triggers.append(norm_trigger)

            # Create risk name
            risk_name = self._generate_risk_name(normalized_categories, normalized_triggers)

            # Group similar risks
            risk_key = f"{risk_name}_{','.join(normalized_categories)}"
            risk_groups[risk_key].append({
                "risk_name": risk_name,
                "categories": normalized_categories,
                "triggers": normalized_triggers,
                "root_causes": risk.get("root_causes", []),
                "early_signals": risk.get("early_signals", [])
            })

        # Merge similar risks
        for risk_key, similar_risks in risk_groups.items():
            merged_risk = self._merge_similar_risks(similar_risks)
            normalized_risks.append(merged_risk)

        return normalized_risks

    def _generate_risk_name(self, categories: List[str], triggers: List[str]) -> str:
        """Generate standardized risk name"""
        if "財務不正" in categories:
            if any(t in ["架空計上", "水増し計上"] for t in triggers):
                return "売上不正"
            return "会計不正"
        elif "品質不正" in categories:
            return "品質不正"
        elif "ハラスメント" in categories or "労務問題" in categories:
            return "ハラスメント"
        elif "情報漏洩" in categories:
            return "情報漏洩"
        elif "ガバナンス不全" in categories:
            return "内部統制機能不全"
        elif "法令違反" in categories:
            return "法令違反"
        else:
            return "その他リスク"

    def _merge_similar_risks(self, similar_risks: List[Dict]) -> Dict:
        """Merge similar risks into one"""
        merged = {
            "risk_id": f"RISK-{self.risk_id_counter:04d}",
            "risk_name": similar_risks[0]["risk_name"],
            "risk_category": list(set(cat for r in similar_risks for cat in r["categories"])),
            "trigger_patterns": list(set(t for r in similar_risks for t in r["triggers"])),
            "early_signals": list(set(s for r in similar_risks for s in r["early_signals"] if s))[:5],
            "root_cause_types": list(set(c for r in similar_risks for c in r["root_causes"])),
            "control_failure_types": [],
            "countermeasure_patterns": []
        }

        # Add control failure types based on root causes
        if "内部統制不備" in merged["root_cause_types"]:
            merged["control_failure_types"].append("第1線機能不全")
        if "監査独立性欠如" in merged["root_cause_types"]:
            merged["control_failure_types"].append("第3線監査形骸化")
        if not merged["control_failure_types"]:
            merged["control_failure_types"].append("第2線監督不備")

        self.risk_id_counter += 1
        return merged

    def normalize_countermeasures(self, countermeasures: List[str]) -> List[str]:
        """Normalize and categorize countermeasures"""
        normalized = []
        for cm in countermeasures:
            for pattern_name, keywords in self.countermeasure_patterns.items():
                if any(kw in cm for kw in keywords):
                    if pattern_name not in normalized:
                        normalized.append(pattern_name)
                    break

        return normalized

    def process(self):
        """Process and normalize risk data"""

        # Load analyzed data
        detailed_risks_file = self.analyzed_dir / "detailed_risks.json"
        summary_file = self.analyzed_dir / "risk_analysis_summary.json"

        if not detailed_risks_file.exists():
            logger.error(f"File not found: {detailed_risks_file}")
            return

        with open(detailed_risks_file, 'r', encoding='utf-8') as f:
            detailed_risks = json.load(f)

        with open(summary_file, 'r', encoding='utf-8') as f:
            summary = json.load(f)

        # Normalize risks
        normalized_risks = self.normalize_risks(detailed_risks)

        # Normalize countermeasures
        normalized_countermeasures = self.normalize_countermeasures(
            summary.get("sample_countermeasures", [])
        )

        # Add countermeasure patterns to risks
        for risk in normalized_risks:
            risk["countermeasure_patterns"] = normalized_countermeasures[:3]
            risk["severity_default"] = 3  # Default severity
            risk["impact_type"] = self._determine_impact_type(risk["risk_category"])
            risk["legal_category"] = []
            risk["case_refs"] = []

        # Remove duplicates
        unique_risks = self._remove_duplicates(normalized_risks)

        # Save normalized dictionary
        output_file = self.output_dir / "risk_dictionary_normalized.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                "version": "1.0",
                "total_risks": len(unique_risks),
                "risks": unique_risks
            }, f, ensure_ascii=False, indent=2)

        logger.info(f"Normalized {len(unique_risks)} risks saved to {output_file}")

        # Create summary statistics
        stats = {
            "total_raw_risks": len(detailed_risks),
            "total_normalized_risks": len(unique_risks),
            "risk_categories": defaultdict(int),
            "trigger_types": defaultdict(int),
            "root_cause_types": defaultdict(int)
        }

        for risk in unique_risks:
            for cat in risk["risk_category"]:
                stats["risk_categories"][cat] += 1
            for trigger in risk["trigger_patterns"]:
                stats["trigger_types"][trigger] += 1
            for cause in risk["root_cause_types"]:
                stats["root_cause_types"][cause] += 1

        stats_file = self.output_dir / "normalization_stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump({
                "total_raw_risks": stats["total_raw_risks"],
                "total_normalized_risks": stats["total_normalized_risks"],
                "risk_categories": dict(stats["risk_categories"]),
                "trigger_types": dict(stats["trigger_types"]),
                "root_cause_types": dict(stats["root_cause_types"])
            }, f, ensure_ascii=False, indent=2)

        logger.info(f"Normalization statistics saved to {stats_file}")

    def _determine_impact_type(self, categories: List[str]) -> List[str]:
        """Determine impact types based on risk categories"""
        impact_types = []

        if any(cat in ["財務不正", "会計不正"] for cat in categories):
            impact_types.append("財務")
        if any(cat in ["法令違反"] for cat in categories):
            impact_types.append("法令")
        if any(cat in ["ハラスメント", "労務問題"] for cat in categories):
            impact_types.append("労務")
        if any(cat in ["品質不正"] for cat in categories):
            impact_types.extend(["レピュテーション", "安全"])
        if any(cat in ["情報漏洩", "情報セキュリティ違反"] for cat in categories):
            impact_types.extend(["法令", "レピュテーション"])

        return list(set(impact_types)) or ["レピュテーション"]

    def _remove_duplicates(self, risks: List[Dict]) -> List[Dict]:
        """Remove duplicate risks based on name and categories"""
        seen = set()
        unique = []

        for risk in risks:
            key = f"{risk['risk_name']}_{','.join(sorted(risk['risk_category']))}"
            if key not in seen:
                seen.add(key)
                unique.append(risk)

        return unique


if __name__ == "__main__":
    normalizer = RiskNormalizer()
    normalizer.process()